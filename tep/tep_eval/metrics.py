"""Detection, diagnosis and event-level alarm metrics. No ground truth in API metrics."""

import numpy as np
from sklearn.metrics import confusion_matrix, f1_score, recall_score


def confirmed_alarm(flags, persistence: int = 3) -> np.ndarray:
    if persistence < 1:
        raise ValueError("persistence must be >= 1")
    flags = np.asarray(flags, dtype=bool)
    result = np.zeros(len(flags), dtype=bool)
    streak = 0
    for i, flag in enumerate(flags):
        streak = streak + 1 if flag else 0
        result[i] = streak >= persistence
    return result


def episode_starts(flags) -> np.ndarray:
    flags = np.asarray(flags, dtype=bool)
    return (
        np.flatnonzero(flags & ~np.r_[False, flags[:-1]])
        if len(flags)
        else np.array([], int)
    )


def evaluate_run(
    labels, raw_alarm, prediction=None, *, persistence=3, sample_minutes=3.0, onset=None
) -> dict:
    y = np.asarray(labels, dtype=int)
    raw = np.asarray(raw_alarm, dtype=bool)
    if y.ndim != 1 or len(y) == 0 or raw.shape != y.shape:
        raise ValueError("Labels and alarms must be nonempty aligned vectors")
    if sample_minutes <= 0 or (onset is not None and not 0 <= onset < len(y)):
        raise ValueError("Invalid sampling interval or onset")
    if onset is None and np.any(y != 0):
        raise ValueError("Faulty runs need an explicit onset for delay measurement")
    alarm = confirmed_alarm(raw, persistence)
    normal = y == 0
    hours = float(normal.sum() * sample_minutes / 60)
    starts = episode_starts(alarm)
    false_events = int(normal[starts].sum())
    active = ~normal
    result = {
        "samples": len(y),
        "normal_hours": hours,
        "false_alarm_episodes": false_events,
        "false_alarms_per_100h": false_events / hours * 100 if hours else None,
        "false_alarm_fraction": float(alarm[normal].mean()) if normal.any() else None,
        "raw_detection_recall": float(raw[active].mean()) if active.any() else None,
        "confirmed_detection_recall": float(alarm[active].mean())
        if active.any()
        else None,
        "detected": None,
        "delay_minutes": None,
    }
    if onset is not None:
        # A false alarm starting BEFORE onset cannot count as a detected event.
        # Reset persistence at onset for the delay computation only.
        post = confirmed_alarm(raw[onset:], persistence)
        first = np.flatnonzero(post)
        result["detected"] = bool(len(first))
        result["delay_minutes"] = (
            float(first[0] * sample_minutes) if len(first) else None
        )
    if prediction is not None:
        pred = np.asarray(prediction, dtype=int)
        if pred.shape != y.shape:
            raise ValueError("Predictions and labels must align")
        classes = sorted(set(y.tolist()))
        result["diagnosis_recall"] = (
            float((pred[active] == y[active]).mean()) if active.any() else None
        )
        result["f1_macro_present_classes"] = float(
            f1_score(y, pred, labels=classes, average="macro", zero_division=0)
        )
    return result


def pooled_diagnosis(labels, predictions) -> dict:
    y, p = np.asarray(labels), np.asarray(predictions)
    classes = sorted(set(y.tolist()))
    return {
        "f1_macro": float(
            f1_score(y, p, labels=classes, average="macro", zero_division=0)
        ),
        "classes": classes,
        "confusion_matrix": confusion_matrix(y, p, labels=classes).tolist(),
        "recall_per_class": dict(
            zip(
                map(str, classes),
                recall_score(
                    y, p, labels=classes, average=None, zero_division=0
                ).tolist(),
            )
        ),
    }


def promotion_decision(
    current: dict,
    candidate: dict,
    *,
    min_f1_gain=0.01,
    max_false_alarm_increase=0.0,
    evidence=None,
) -> dict:
    """Comparable validation, minimum gain AND paired-run evidence; never deploys."""
    identity = (
        "dataset_fingerprint",
        "evaluation_protocol",
        "partition",
        "evaluation_ids",
    )
    if any(
        current.get(k) != candidate.get(k) or current.get(k) is None for k in identity
    ):
        return {"promote": False, "reason": "incomparable_evaluations"}
    if current["partition"] != "validation":
        return {"promote": False, "reason": "promotion_requires_validation"}
    required = ("f1_macro", "false_alarms_per_100h")
    if any(d.get(k) is None for d in (current, candidate) for k in required):
        return {"promote": False, "reason": "missing_metrics"}
    if not all(np.isfinite(d[k]) for d in (current, candidate) for k in required):
        return {"promote": False, "reason": "nonfinite_metrics"}
    gain = candidate["f1_macro"] - current["f1_macro"]
    increase = candidate["false_alarms_per_100h"] - current["false_alarms_per_100h"]
    accept = gain >= min_f1_gain and increase <= max_false_alarm_increase
    if accept and (not evidence or not evidence.get("eligible_for_promotion")):
        return {
            "promote": False,
            "reason": "independent_run_evidence_required",
            "f1_gain": gain,
            "false_alarm_increase_per_100h": increase,
        }
    return {
        "promote": bool(accept),
        "reason": "criteria_met" if accept else "criteria_not_met",
        "f1_gain": gain,
        "false_alarm_increase_per_100h": increase,
        "note": "Human review and traceable new training data remain required; no automatic deployment",
    }
