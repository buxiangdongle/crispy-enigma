from datetime import UTC, datetime, timedelta

from iot_monitor.alerts import AlertEngine
from iot_monitor.models import TelemetryPayload


def make_payload(index: int, temperature: float, vibration: float = 1.0) -> TelemetryPayload:
    return TelemetryPayload(
        timestamp=datetime(2026, 6, 23, 8, 0, tzinfo=UTC) + timedelta(seconds=index),
        device_id="press-01",
        temperature_c=temperature,
        vibration_g=vibration,
        current_a=10.0,
        rpm=1400,
        status="normal",
    )


def test_threshold_alert_for_overheating() -> None:
    engine = AlertEngine()

    alerts = engine.evaluate(make_payload(1, 91.0))

    assert any(alert.code == "overheating" and alert.severity == "critical" for alert in alerts)


def test_trend_alert_for_rising_temperature() -> None:
    engine = AlertEngine()

    for index, temperature in enumerate([70.0, 71.5, 72.0, 73.2, 74.8]):
        alerts = engine.evaluate(make_payload(index, temperature))

    assert any(alert.code == "rising_temperature_trend" for alert in alerts)
