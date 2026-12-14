import numpy as np
import pandas as pd
import pytest

from tep_eval.data import FEATURES, load_braatz, load_rieth_csv
from tep_eval.features import (
    assert_disjoint_runs,
    rolling_features,
    temporal_indices,
    window_features,
)


def test_normal_file_is_transposed_and_remains_normal(tmp_path):
    p = tmp_path / "d00.dat"
    np.savetxt(p, np.arange(52 * 500).reshape(52, 500))
    run = load_braatz(p)
    assert run.values.shape == (500, 52)
    assert run.values[1, 0] == 1
    assert not run.labels.any()
    assert run.onset is None


def test_test_fault_starts_at_zero_based_160(tmp_path):
    p = tmp_path / "d03_te.dat"
    np.savetxt(p, np.zeros((960, 52)))
    r = load_braatz(p)
    assert r.onset == 160
    assert np.all(r.labels[:160] == 0)
    assert np.all(r.labels[160:] == 3)


def test_training_fault_is_present_from_first_sample(tmp_path):
    p = tmp_path / "d09.dat"
    np.savetxt(p, np.zeros((480, 52)))
    r = load_braatz(p)
    assert r.onset == 0
    assert np.all(r.labels == 9)


@pytest.mark.parametrize("shape", [(500, 51), (480, 52), (52, 52)])
def test_loader_rejects_unexpected_shapes(tmp_path, shape):
    p = tmp_path / "d00.dat"
    np.savetxt(p, np.zeros(shape))
    with pytest.raises(ValueError):
        load_braatz(p)


def test_nan_is_rejected(tmp_path):
    p = tmp_path / "d00.dat"
    np.savetxt(p, np.full((500, 52), np.nan))
    with pytest.raises(ValueError, match="Nonfinite"):
        load_braatz(p)


def test_online_window_matches_offline_and_notebook_sample_std():
    x = np.random.default_rng(42).normal(size=(40, 52))
    offline = rolling_features(x, 10)
    for t in (9, 20, 39):
        online = window_features(x[t - 9 : t + 1], 10)
        np.testing.assert_allclose(online, offline[t], atol=1e-12)
        np.testing.assert_allclose(
            online[104:], np.std(x[t - 9 : t + 1], axis=0, ddof=1)
        )
    assert offline.shape == (40, 156)


def test_features_never_read_the_future():
    x = np.random.default_rng(3).normal(size=(30, 52))
    before = rolling_features(x)
    x[20:] = 100000
    np.testing.assert_array_equal(rolling_features(x)[:20], before[:20])


def test_windows_do_not_cross_runs():
    a, b = np.ones((10, 52)), np.full((10, 52), 99)
    assert np.all(window_features(a)[52:104] == 1)
    assert np.all(window_features(b)[52:104] == 99)


def test_purge_prevents_shared_raw_readings_between_partitions():
    parts = temporal_indices(480, 10)
    used = {}
    for name, idx in parts.items():
        used[name] = {j for i in idx for j in range(i - 9, i + 1)}
    for a, b in [
        ("fit", "calibration"),
        ("calibration", "validation"),
        ("fit", "validation"),
    ]:
        assert used[a].isdisjoint(used[b])


def test_duplicate_run_is_rejected():
    with pytest.raises(ValueError, match="Repeated"):
        assert_disjoint_runs({"train": ["r1"], "test": ["r1"]})


def test_incomplete_window_rejected():
    with pytest.raises(ValueError):
        window_features(np.zeros((9, 52)))


def test_rieth_labels_use_explicit_onset_and_sample_base(tmp_path):
    df = pd.DataFrame(np.ones((6, 52)), columns=list(FEATURES))
    df["faultNumber"], df["simulationRun"], df["sample"] = 1, 2, np.arange(1, 7)
    p = tmp_path / "export.csv"
    df.to_csv(p, index=False)
    r = load_rieth_csv(p, faulty_onset=2, sample_base=1)[0]
    assert r.labels.tolist() == [0, 0, 1, 1, 1, 1]
    df.loc[3, "sample"] = 3
    df.to_csv(p, index=False)
    with pytest.raises(ValueError, match="Samples"):
        load_rieth_csv(p, faulty_onset=2, sample_base=1)
