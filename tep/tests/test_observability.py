import json
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_templates_match_proposed_service_and_metrics():
    monitor = yaml.safe_load(
        (ROOT / "observability/tep/servicemonitor.yaml").read_text()
    )
    assert (
        monitor["spec"]["selector"]["matchLabels"]["app.kubernetes.io/name"]
        == "tep-api"
    )
    assert monitor["spec"]["namespaceSelector"]["matchNames"] == ["tep"]
    assert monitor["spec"]["endpoints"][0]["path"] == "/metrics"
    rules = yaml.safe_load((ROOT / "observability/tep/alerts.yaml").read_text())
    alarm = rules["spec"]["groups"][0]["rules"][0]
    assert alarm["for"] == "0m"  # N samples are confirmed durably by the application.
    assert "tep_plant_alarm_active" in alarm["expr"]


def test_dashboard_is_a_template_for_tep_not_iris():
    dashboard = json.loads((ROOT / "observability/tep/dashboard.json").read_text())
    expressions = [t["expr"] for p in dashboard["panels"] for t in p["targets"]]
    assert any("tep_http_requests_total" in e for e in expressions)
    assert any("tep_plant_alarm_active" in e for e in expressions)
    assert not any("model_predictions_total" in e for e in expressions)
    assert all("rate(" in e for e in expressions if "bucket" in e)
