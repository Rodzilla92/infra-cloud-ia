"""Canonical run representation. All indices are zero based."""

from dataclasses import dataclass
from pathlib import Path
import hashlib

import numpy as np
import pandas as pd

FEATURES = tuple(
    [f"XMEAS_{i:02d}" for i in range(1, 42)] + [f"XMV_{i:02d}" for i in range(1, 12)]
)


@dataclass
class Run:
    run_id: str
    values: np.ndarray
    labels: np.ndarray
    onset: int | None
    fault: int
    source: str = "braatz"

    def __post_init__(self):
        self.values = np.asarray(self.values, dtype=float)
        self.labels = np.asarray(self.labels, dtype=int)
        if (
            self.values.ndim != 2
            or self.values.shape[1] != 52
            or len(self.values) != len(self.labels)
            or not len(self.labels)
        ):
            raise ValueError(
                "Each run needs nonempty readings with exactly 52 features and one label per reading"
            )
        if not np.isfinite(self.values).all():
            raise ValueError("Nonfinite sensor readings are not accepted")
        if self.onset is not None and not 0 <= self.onset < len(self.labels):
            raise ValueError("Fault onset is outside the run")


def load_braatz(path: Path) -> Run:
    import re

    match = re.fullmatch(r"d(\d{2})(_te)?\.dat", path.name)
    if not match:
        raise ValueError(f"Unexpected Braatz filename: {path.name}")
    fault, test = int(match[1]), bool(match[2])
    if not 0 <= fault <= 21:
        raise ValueError("Braatz fault must be between 0 and 21")
    x = np.loadtxt(path)
    if x.ndim == 2 and x.shape[0] == 52 and x.shape[1] != 52:
        x = x.T
    expected = 960 if test else (500 if fault == 0 else 480)
    if x.shape != (expected, 52):
        raise ValueError(f"{path.name}: got {x.shape}, expected {(expected, 52)}")
    onset = None if fault == 0 else (160 if test else 0)
    labels = np.zeros(expected, dtype=int)
    if onset is not None:
        labels[onset:] = fault
    return Run(path.stem, x, labels, onset, fault)


def load_braatz_set(directory: Path, test: bool = False) -> list[Run]:
    suffix = "_te" if test else ""
    return [load_braatz(directory / f"d{f:02d}{suffix}.dat") for f in range(22)]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_rieth_csv(path: Path, *, faulty_onset: int, sample_base: int) -> list[Run]:
    """Import a caller-supplied CSV export; never guess onset or index convention.

    Require faultNumber, simulationRun, sample, xmeas_1..41, xmv_1..11.
    faulty_onset is a ZERO-BASED onset after subtracting sample_base.
    This converter does not download/validate the original RData source.
    """
    df = pd.read_csv(path)
    rename = {f"xmeas_{i}": f"XMEAS_{i:02d}" for i in range(1, 42)}
    rename.update({f"xmv_{i}": f"XMV_{i:02d}" for i in range(1, 12)})
    df = df.rename(columns=rename)
    required = {"faultNumber", "simulationRun", "sample", *FEATURES}
    if not required.issubset(df.columns):
        raise ValueError(f"Missing columns: {sorted(required - set(df.columns))}")
    runs = []
    for (fault, run_id), part in df.groupby(
        ["faultNumber", "simulationRun"], sort=True
    ):
        if fault != int(fault) or not 0 <= fault <= 20:
            raise ValueError(
                "Unexpected Rieth fault number; verify the original dataset mapping"
            )
        part = part.sort_values("sample")
        indices = part["sample"].to_numpy() - sample_base
        if not np.array_equal(indices, np.arange(len(part))):
            raise ValueError(
                "Samples must be contiguous, unique and start at sample_base"
            )
        onset = None if fault == 0 else faulty_onset
        labels = (
            np.where(indices >= faulty_onset, int(fault), 0)
            if fault
            else np.zeros(len(part), int)
        )
        runs.append(
            Run(
                f"{path.stem}:fault{int(fault)}:run{run_id}",
                part[list(FEATURES)].to_numpy(),
                labels,
                onset,
                int(fault),
                "rieth",
            )
        )
    return runs
