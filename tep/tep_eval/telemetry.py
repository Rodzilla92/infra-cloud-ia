"""Optional metric emitter for the API owner. NO per-pod alarm counter/state.

Only call confirm/update methods after a durable, ordered, deduplicated decision.
These metrics describe predictions, not true model accuracy (needs labels offline).
"""

from prometheus_client import Counter, Gauge, Histogram


class Telemetry:
    def __init__(self, registry):
        self.predictions = Counter(
            "tep_predictions_total",
            "Served classifications",
            ["model_version", "decision"],
            registry=registry,
        )
        self.duration = Histogram(
            "tep_prediction_duration_seconds",
            "Feature construction and inference latency per window",
            ["model_version"],
            registry=registry,
            buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
        )
        self.errors = Counter(
            "tep_prediction_errors_total",
            "Failed prediction requests",
            ["reason"],
            registry=registry,
        )
        self.requests = Counter(
            "tep_http_requests_total",
            "Completed HTTP requests",
            ["route", "status_class"],
            registry=registry,
        )
        self.http_duration = Histogram(
            "tep_http_request_duration_seconds",
            "End-to-end HTTP latency including persistence",
            ["route"],
            registry=registry,
            buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5),
        )
        self.alarm_events = Counter(
            "tep_alarm_events_total",
            "New confirmed alarm episodes",
            ["model_version"],
            registry=registry,
        )
        self.active = Gauge(
            "tep_plant_alarm_active",
            "Durable confirmed alarm state: 0/1",
            ["plant_id"],
            registry=registry,
        )

    def record_prediction(self, version, fault_detected, seconds):
        if seconds < 0:
            raise ValueError("Duration must be nonnegative")
        self.predictions.labels(version, "fault" if fault_detected else "normal").inc()
        self.duration.labels(version).observe(seconds)

    def record_alarm_event(self, version):
        self.alarm_events.labels(version).inc()

    def record_request(self, route, status_class, seconds):
        if route not in {"/predict", "/predict/batch", "/healthz", "other"}:
            raise ValueError("Use route templates, not arbitrary URLs")
        if status_class not in {"2xx", "3xx", "4xx", "5xx"} or seconds < 0:
            raise ValueError("Invalid HTTP status class or duration")
        self.requests.labels(route, status_class).inc()
        self.http_duration.labels(route).observe(seconds)

    def publish_plant_state(self, plant_id, active):
        self.active.labels(str(plant_id)).set(int(bool(active)))
