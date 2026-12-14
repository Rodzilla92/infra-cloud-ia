import numpy as np
import pytest
from prometheus_client import CollectorRegistry, generate_latest

from tep_eval.metrics import (
    confirmed_alarm,
    episode_starts,
    evaluate_run,
    promotion_decision,
)
from tep_eval.pca import PCAReference
from tep_eval.telemetry import Telemetry


def test_persistence_and_episodes_are_different_from_positive_samples():
    flags = [1, 1, 1, 1, 0, 1, 1, 1]
    confirmed = confirmed_alarm(flags, 3)
    assert confirmed.tolist() == [False, False, True, True, False, False, False, True]
    assert episode_starts(confirmed).tolist() == [2, 7]
    result = evaluate_run(np.zeros(8), flags, persistence=3)
    assert result["false_alarm_episodes"] == 2
    assert result["normal_hours"] == 0.4
    assert result["false_alarms_per_100h"] == 500


def test_pre_fault_false_alarm_does_not_produce_zero_delay():
    r = evaluate_run([0, 0, 0, 1, 1, 1, 1], np.ones(7), onset=3, persistence=3)
    assert r["false_alarm_episodes"] == 1
    assert r["delay_minutes"] == 6


def test_missed_fault_is_reported_not_discarded():
    r = evaluate_run([0, 1, 1], [0, 0, 0], onset=1)
    assert r["detected"] is False
    assert r["delay_minutes"] is None


def test_detection_is_not_diagnosis():
    r = evaluate_run([1, 1, 1, 1], [1, 1, 1, 1], [2, 2, 2, 2], onset=0, persistence=1)
    assert r["raw_detection_recall"] == 1
    assert r["diagnosis_recall"] == 0
    assert r["false_alarms_per_100h"] is None


def test_state_resets_between_runs():
    assert not confirmed_alarm([1, 1], 3).any()
    assert not confirmed_alarm([1], 3).any()


@pytest.mark.parametrize("n", [0, -1])
def test_invalid_persistence(n):
    with pytest.raises(ValueError):
        confirmed_alarm([1], n)


def test_pca_detects_large_residual_and_does_not_refit_on_calibration():
    rng = np.random.default_rng(123)
    normal = rng.normal(size=(300, 52))
    pca = PCAReference().fit(normal)
    center = pca.scaler.mean_.copy()
    pca.calibrate(rng.normal(size=(120, 52)))
    np.testing.assert_array_equal(center, pca.scaler.mean_)
    assert pca.alarm(np.full((5, 52), 100)).all()
    assert pca.t2_limit > 0 and pca.spe_limit > 0


def evaluation(**kwargs):
    return {
        "dataset_fingerprint": "same-data",
        "evaluation_protocol": "v1",
        "partition": "validation",
        "evaluation_ids": ["normal-2", "fault-3"],
        "f1_macro": 0.7,
        "false_alarms_per_100h": 2.0,
        **kwargs,
    }


def test_promotion_rejects_better_f1_with_more_false_alarms():
    r = promotion_decision(
        evaluation(), evaluation(f1_macro=0.9, false_alarms_per_100h=3)
    )
    assert not r["promote"]


def test_promotion_accepts_minimum_gain_without_more_alarms():
    assert promotion_decision(
        evaluation(),
        evaluation(f1_macro=0.72),
        evidence={"eligible_for_promotion": True},
    )["promote"]


def test_point_estimates_alone_do_not_authorize_promotion():
    r = promotion_decision(evaluation(), evaluation(f1_macro=0.9))
    assert not r["promote"]
    assert r["reason"] == "independent_run_evidence_required"


def test_promotion_never_uses_test_or_different_runs():
    assert not promotion_decision(
        evaluation(partition="test"), evaluation(partition="test")
    )["promote"]
    assert not promotion_decision(
        evaluation(), evaluation(evaluation_ids=["other-run"])
    )["promote"]


def test_metrics_exposition_does_not_call_prediction_count_accuracy():
    registry = CollectorRegistry()
    m = Telemetry(registry)
    m.record_prediction("candidate1", True, 0.025)
    m.record_alarm_event("candidate1")
    m.publish_plant_state("plant-01", True)
    text = generate_latest(registry).decode()
    assert (
        'tep_predictions_total{decision="fault",model_version="candidate1"} 1.0' in text
    )
    assert 'tep_plant_alarm_active{plant_id="plant-01"} 1.0' in text
    assert "accuracy" not in text
