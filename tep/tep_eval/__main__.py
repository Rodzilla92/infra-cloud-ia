"""Run with python -m tep_eval download|evaluate from tep/."""

import argparse
import concurrent.futures
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time
import urllib.request

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from lightgbm import LGBMClassifier

from .data import load_braatz, load_braatz_set, sha256
from .features import feature_names, rolling_features, temporal_indices
from .metrics import evaluate_run, pooled_diagnosis
from .pca import PCAReference

BRAATZ_COMMIT = "0643318858ce7c87292bd59820b459e12a13d009"
BASE = f"https://raw.githubusercontent.com/camaramm/tennessee-eastman-profBraatz/{BRAATZ_COMMIT}"
PROTOCOL = "braatz-exploratory-60-20-20-purged-v1"


def download(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    paths = [directory / f"d{f:02d}{s}.dat" for f in range(22) for s in ("", "_te")]

    def fetch(p):
        if not p.exists():
            with urllib.request.urlopen(f"{BASE}/{p.name}", timeout=60) as response:
                data = response.read()
            tmp = p.with_suffix(".download")
            tmp.write_bytes(data)
            tmp.replace(p)
        r = load_braatz(p)  # fail on HTML, truncation or unexpected shapes
        return {
            "file": p.name,
            "sha256": sha256(p),
            "shape": list(r.values.shape),
            "onset_index": r.onset,
            "fault": r.fault,
            "source_url": f"{BASE}/{p.name}",
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        files = list(pool.map(fetch, paths))
    manifest = {
        "dataset": "Braatz",
        "source_commit": BRAATZ_COMMIT,
        "sample_minutes": 3,
        "files": files,
    }
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Verified {len(files)} files. Manifest: {directory / 'manifest.json'}")


def build_segments(runs, window):
    parts = {p: [] for p in ("fit", "calibration", "validation")}
    for run in runs:
        x = rolling_features(run.values, window)
        # Use SAME sampled rows for both raw and windowed candidates.
        for name, idx in temporal_indices(len(run.labels), window=10).items():
            parts[name].append((run, idx, x[idx]))
    return parts


def stack(segments):
    return np.concatenate([x for _, _, x in segments]), np.concatenate(
        [r.labels[i] for r, i, _ in segments]
    )


def estimate(model_name, x, y, cal_x, cal_y):
    start = time.perf_counter()
    if model_name == "always_normal":
        return None, None, time.perf_counter() - start
    if model_name == "pca":
        model = PCAReference().fit(x[y == 0]).calibrate(cal_x[cal_y == 0])
        return model, None, time.perf_counter() - start
    if model_name == "logistic":
        model = make_pipeline(
            StandardScaler(), LogisticRegression(C=1, max_iter=500, random_state=42)
        )
    elif model_name == "random_forest":
        model = RandomForestClassifier(
            n_estimators=100, min_samples_leaf=5, random_state=42, n_jobs=2
        )
    else:
        model = LGBMClassifier(
            n_estimators=150,
            num_leaves=31,
            min_child_samples=20,
            learning_rate=0.1,
            random_state=42,
            n_jobs=2,
            verbosity=-1,
        )
    model.fit(x, y)
    normal_column = list(model.classes_).index(0)
    cal_score = 1 - model.predict_proba(cal_x[cal_y == 0])[:, normal_column]
    threshold = float(np.quantile(cal_score, 0.95))
    return model, threshold, time.perf_counter() - start


def predict(model_name, model, threshold, x):
    if model_name == "always_normal":
        return np.zeros(len(x), bool), np.zeros(len(x), int)
    if model_name == "pca":
        return model.alarm(x), None  # PCA detects; it does NOT diagnose the fault type.
    scores = model.predict_proba(x)
    return (1 - scores[:, list(model.classes_).index(0)]) > threshold, model.classes_[
        scores.argmax(axis=1)
    ]


def evaluate(args):
    directory, out = args.data_dir, args.output_dir
    manifest = json.loads((directory / "manifest.json").read_text())
    if manifest.get("source_commit") != BRAATZ_COMMIT:
        raise ValueError("Unexpected source revision")
    for item in manifest["files"]:
        if sha256(directory / item["file"]) != item["sha256"]:
            raise ValueError(f"Dataset hash mismatch: {item['file']}")
    fingerprint = hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode()
    ).hexdigest()
    train = load_braatz_set(directory)
    test = load_braatz_set(directory, test=True)
    out.mkdir(parents=True, exist_ok=True)
    summaries, by_run, curves, predictions = [], [], [], []
    for name in args.models:
        window = 10 if name.endswith("_window") else 1
        segments = build_segments(train, window)
        x, y = stack(segments["fit"])
        cx, cy = stack(segments["calibration"])
        model, threshold, fit_seconds = estimate(name, x, y, cx, cy)
        # Bundle includes preprocessor, explicit class IDs and feature order.
        # Never load a pickle/joblib from an untrusted source.
        bundle = {
            "estimator": model,
            "threshold": threshold,
            "classes": getattr(model, "classes_", None),
            "features": feature_names(window),
            "window": window,
            "persistence": args.persistence,
            "sample_minutes": 3,
            "dataset_fingerprint": fingerprint,
            "evaluation_protocol": PROTOCOL,
            "warning": "EXPLORATORY reference, not approved for production",
        }
        model_path = out / f"{name}.joblib"
        joblib.dump(bundle, model_path)
        whole_test = [
            (r, np.arange(9, len(r.labels)), rolling_features(r.values, window)[9:])
            for r in test
        ]
        for partition, records in [
            ("validation", segments["validation"]),
            ("exploratory_test", whole_test),
        ]:
            pooled_y, pooled_pred, rows = [], [], []
            latencies = []
            for run, idx, rx in records:
                start = time.perf_counter()
                flags, pred = predict(name, model, threshold, rx)
                latencies.append(time.perf_counter() - start)
                labels = run.labels[idx]
                onset = (
                    int(np.flatnonzero(labels != 0)[0]) if (labels != 0).any() else None
                )
                stats = evaluate_run(
                    labels, flags, pred, persistence=args.persistence, onset=onset
                )
                row = {
                    "model": name,
                    "partition": partition,
                    "run_id": run.run_id,
                    "fault": run.fault,
                    **stats,
                }
                rows.append(row)
                by_run.append(row)
                pooled_y.extend(labels.tolist())
                if pred is not None:
                    pooled_pred.extend(pred.tolist())
                # Curves only on calibration; do not choose N on test results.
                for sample, truth, flag, diagnosis in zip(
                    idx, labels, flags, pred if pred is not None else [None] * len(idx)
                ):
                    predictions.append(
                        {
                            "model": name,
                            "partition": partition,
                            "run_id": run.run_id,
                            "sample": int(sample),
                            "truth": int(truth),
                            "raw_alarm": bool(flag),
                            "diagnosis": int(diagnosis)
                            if diagnosis is not None
                            else None,
                        }
                    )
            hours = sum(r["normal_hours"] for r in rows)
            false_events = sum(r["false_alarm_episodes"] for r in rows)
            delays = [
                r["delay_minutes"] for r in rows if r["delay_minutes"] is not None
            ]
            diag = (
                pooled_diagnosis(pooled_y, pooled_pred)
                if pooled_pred
                else {"f1_macro": None}
            )
            summary = {
                "model": name,
                "partition": partition,
                "dataset_fingerprint": fingerprint,
                "evaluation_protocol": PROTOCOL,
                "evaluation_ids": [f"{r.run_id}:{i[0]}-{i[-1]}" for r, i, _ in records],
                "window": window,
                "persistence": args.persistence,
                "threshold": threshold,
                "fit_seconds": fit_seconds,
                "batch_predict_seconds": sum(latencies),
                "normal_hours": hours,
                "false_alarm_episodes": false_events,
                "false_alarms_per_100h": false_events / hours * 100 if hours else None,
                "fault_runs": sum(r["detected"] is not None for r in rows),
                "detected_fault_runs": sum(r["detected"] is True for r in rows),
                "median_delay_minutes_detected_only": float(np.median(delays))
                if delays
                else None,
                "model_sha256": sha256(model_path),
                **diag,
            }
            if name == "pca":
                summary.update(
                    t2_limit=model.t2_limit,
                    spe_limit=model.spe_limit,
                    components=int(model.pca.n_components_),
                )
            summaries.append(summary)
            print(
                name,
                partition,
                "F1:",
                diag["f1_macro"],
                "FA/100h:",
                summary["false_alarms_per_100h"],
                flush=True,
            )
        for n in (1, 2, 3, 4, 5):
            stats = []
            for run, idx, rx in segments["calibration"]:
                flags, pred = predict(name, model, threshold, rx)
                yy = run.labels[idx]
                onset = int(np.flatnonzero(yy != 0)[0]) if (yy != 0).any() else None
                stats.append(evaluate_run(yy, flags, pred, persistence=n, onset=onset))
            h = sum(s["normal_hours"] for s in stats)
            d = [s["delay_minutes"] for s in stats if s["delay_minutes"] is not None]
            curves.append(
                {
                    "model": name,
                    "partition": "calibration",
                    "N": n,
                    "normal_hours": h,
                    "false_alarms_per_100h": sum(
                        s["false_alarm_episodes"] for s in stats
                    )
                    / h
                    * 100,
                    "detected_fault_runs": sum(s["detected"] is True for s in stats),
                    "median_delay_minutes_detected_only": float(np.median(d))
                    if d
                    else None,
                }
            )
    (out / "summary.json").write_text(
        json.dumps(summaries, indent=2, allow_nan=False) + "\n"
    )
    pd.DataFrame(by_run).to_csv(out / "per_run.csv", index=False)
    pd.DataFrame(curves).to_csv(out / "persistence_calibration.csv", index=False)
    pd.DataFrame(predictions).to_csv(out / "predictions.csv", index=False)
    metadata = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_commit": BRAATZ_COMMIT,
        "dataset_fingerprint": fingerprint,
        "evaluation_protocol": PROTOCOL,
        "models": args.models,
        "persistence": args.persistence,
        "hyperparameter_search": False,
        "code_sha256": {
            p.name: sha256(p) for p in sorted(Path(__file__).parent.glob("*.py"))
        },
        "versions": {
            p: importlib.metadata.version(p)
            for p in ("numpy", "pandas", "scipy", "scikit-learn", "lightgbm", "joblib")
        },
        "limitations": [
            "One training run per condition; temporal validation is not independent-run validation",
            "Braatz test was already explored in the Course 1 notebook; this is not a fresh final holdout",
            "Counts are simulated samples every 3 minutes, not HTTP request durations",
            "No deployment or automatic promotion performed",
        ],
    }
    (out / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    (out / "source_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("download")
    d.add_argument("--data-dir", type=Path, default=Path("data/braatz"))
    e = sub.add_parser("evaluate")
    e.add_argument("--data-dir", type=Path, default=Path("data/braatz"))
    e.add_argument("--output-dir", type=Path, default=Path("results/braatz-poc"))
    names = [
        "always_normal",
        "pca",
        "logistic",
        "random_forest",
        "lightgbm",
        "lightgbm_window",
    ]
    e.add_argument("--models", nargs="+", choices=names, default=names)
    e.add_argument("--persistence", type=int, default=3)
    args = p.parse_args()
    if args.command == "download":
        download(args.data_dir)
    else:
        if args.persistence < 1:
            p.error("persistence must be >= 1")
        evaluate(args)


if __name__ == "__main__":
    main()
