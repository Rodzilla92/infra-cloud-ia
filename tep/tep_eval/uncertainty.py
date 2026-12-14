"""Paired bootstrap by independent run, not by overlapping sample/window."""

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from .metrics import evaluate_run


def paired_run_bootstrap(
    current: pd.DataFrame,
    candidate: pd.DataFrame,
    *,
    persistence=3,
    iterations=500,
    seed=42,
) -> dict:
    keys = ["run_id", "sample"]
    required = {*keys, "truth", "diagnosis", "raw_alarm"}
    for frame in (current, candidate):
        if not required.issubset(frame.columns) or frame.duplicated(keys).any():
            raise ValueError(
                "Expected unique (run_id, sample) predictions for ONE model and partition"
            )
    a, b = [f.sort_values(keys).reset_index(drop=True) for f in (current, candidate)]
    if len(a) != len(b) or not a[keys + ["truth"]].equals(b[keys + ["truth"]]):
        raise ValueError("Evaluations must contain the same runs, samples and labels")
    if a["diagnosis"].isna().any() or b["diagnosis"].isna().any():
        raise ValueError(
            "Diagnosis comparison is not applicable to a detector-only baseline"
        )
    if iterations < 100:
        raise ValueError("Use at least 100 bootstrap iterations")
    groups = [
        (g.index.to_numpy(), bool((g.truth == 0).all()))
        for _, g in a.groupby("run_id", sort=True)
    ]
    normal = [g for g, is_normal in groups if is_normal]
    faulty = [g for g, is_normal in groups if not is_normal]
    if len(normal) < 2 or len(faulty) < 2:
        return {
            "eligible_for_promotion": False,
            "reason": "insufficient_independent_runs",
            "normal_runs": len(normal),
            "faulty_runs": len(faulty),
        }
    # Normal/fault strata keep the normal exposure defined in each resample.
    # Multiple faulty runs per class are still necessary for class-specific CIs.
    rng = np.random.default_rng(seed)
    classes = sorted(a.truth.unique().tolist())
    differences = []
    for _ in range(iterations):
        picked = [normal[i] for i in rng.integers(len(normal), size=len(normal))]
        picked += [faulty[i] for i in rng.integers(len(faulty), size=len(faulty))]
        idx = np.concatenate(picked)
        gain = f1_score(
            b.truth.iloc[idx],
            b.diagnosis.iloc[idx],
            labels=classes,
            average="macro",
            zero_division=0,
        )
        gain -= f1_score(
            a.truth.iloc[idx],
            a.diagnosis.iloc[idx],
            labels=classes,
            average="macro",
            zero_division=0,
        )
        rates = []
        for f in (a, b):
            hours = events = 0
            for group_idx in picked:
                g = f.iloc[group_idx]
                yy = g.truth.to_numpy()
                onset = int(np.flatnonzero(yy != 0)[0]) if np.any(yy != 0) else None
                stats = evaluate_run(
                    yy, g.raw_alarm.to_numpy(), persistence=persistence, onset=onset
                )
                hours += stats["normal_hours"]
                events += stats["false_alarm_episodes"]
            rates.append(events / hours * 100)
        differences.append((gain, rates[1] - rates[0]))
    ci = np.quantile(differences, [0.025, 0.975], axis=0)
    return {
        "eligible_for_promotion": bool(ci[0, 0] > 0 and ci[1, 1] <= 0),
        "reason": "paired_run_bootstrap",
        "iterations": iterations,
        "seed": seed,
        "f1_gain_ci95": ci[:, 0].tolist(),
        "false_alarm_increase_ci95": ci[:, 1].tolist(),
        "normal_runs": len(normal),
        "faulty_runs": len(faulty),
    }
