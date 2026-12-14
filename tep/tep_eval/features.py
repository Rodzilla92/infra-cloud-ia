"""The same transformation for offline evaluation and future API inference."""

import numpy as np
import pandas as pd
from .data import FEATURES


def feature_names(window: int) -> list[str]:
    if window == 1:
        return list(FEATURES)
    if window < 2:
        raise ValueError("window must be positive")
    return (
        list(FEATURES)
        + [f"{s}_media" for s in FEATURES]
        + [f"{s}_desvio" for s in FEATURES]
    )


def rolling_features(readings: np.ndarray, window: int = 10) -> np.ndarray:
    x = np.asarray(readings, dtype=float)
    if x.ndim != 2 or x.shape[1] != 52 or not np.isfinite(x).all():
        raise ValueError("Expected finite readings with 52 columns")
    feature_names(window)  # validate window
    if window == 1:
        return x.copy()
    df = pd.DataFrame(x)
    # Match the notebook: sample std (ddof=1), current reading included.
    mean = df.rolling(window, min_periods=1).mean().to_numpy()
    std = df.rolling(window, min_periods=2).std(ddof=1).fillna(0).to_numpy()
    return np.concatenate([x, mean, std], axis=1)


def window_features(readings: np.ndarray, window: int = 10) -> np.ndarray:
    """Exactly one complete client-supplied window. Oldest observation first."""
    x = np.asarray(readings, dtype=float)
    if x.shape != (window, 52):
        raise ValueError(f"Expected a complete ({window}, 52) window")
    return rolling_features(x, window)[-1]


def temporal_indices(n: int, window: int = 10) -> dict[str, np.ndarray]:
    """60/20/20 within ONE training run, with window-1 purge at boundaries.

    Exploratory fallback only: this is NOT independent-run validation.
    Each split's first usable feature window contains raw data from that split only.
    """
    if window < 1 or n < 5 * window:
        raise ValueError("Run too short for a purged temporal split")
    a, b = int(n * 0.6), int(n * 0.8)
    return {
        "fit": np.arange(window - 1, a),
        "calibration": np.arange(a + window - 1, b),
        "validation": np.arange(b + window - 1, n),
    }


def assert_disjoint_runs(partitions: dict[str, list[str]]) -> None:
    seen: set[str] = set()
    for name, ids in partitions.items():
        if len(ids) != len(set(ids)) or seen.intersection(ids):
            raise ValueError(f"Repeated run in partition {name}")
        seen.update(ids)
