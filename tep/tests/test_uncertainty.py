import pandas as pd
import pytest
from tep_eval.uncertainty import paired_run_bootstrap


def predictions(n_normal=2):
    rows = []
    for run in range(n_normal + 2):
        truth = 0 if run < n_normal else 1
        for i in range(5):
            rows.append(
                {
                    "run_id": f"run{run}",
                    "sample": i,
                    "truth": truth,
                    "diagnosis": truth,
                    "raw_alarm": bool(truth),
                }
            )
    return pd.DataFrame(rows)


def test_one_normal_run_cannot_support_a_promotion():
    a = predictions(n_normal=1)
    r = paired_run_bootstrap(a, a)
    assert not r["eligible_for_promotion"]
    assert r["reason"] == "insufficient_independent_runs"


def test_bootstrap_same_model_has_no_improvement():
    a = predictions()
    r = paired_run_bootstrap(a, a, iterations=100)
    assert r["f1_gain_ci95"] == [0.0, 0.0]
    assert r["false_alarm_increase_ci95"] == [0.0, 0.0]
    assert not r["eligible_for_promotion"]


def test_bootstrap_uses_aligned_samples():
    a = predictions()
    with pytest.raises(ValueError, match="same runs"):
        paired_run_bootstrap(a, a.iloc[1:])


def test_bootstrap_rejects_duplicate_predictions():
    a = predictions()
    with pytest.raises(ValueError, match="unique"):
        paired_run_bootstrap(a, pd.concat([a, a]))
