from datetime import UTC, datetime

from iot_monitor.alerts import AlertEngine
from iot_monitor.models import TelemetryPayload
from iot_monitor.storage import SQLiteStore


def test_store_saves_latest_device_and_alert(tmp_path) -> None:
    store = SQLiteStore(str(tmp_path / "iot.db"))
    payload = TelemetryPayload(
        timestamp=datetime(2026, 6, 23, 8, 30, tzinfo=UTC),
        device_id="press-01",
        temperature_c=91.0,
        vibration_g=1.8,
        current_a=11.2,
        rpm=1450,
        status="critical",
    )

    store.save_telemetry(payload)
    for alert in AlertEngine().evaluate(payload):
        store.save_alert(alert)

    latest = store.latest_for_device("press-01")
    alerts = store.recent_alerts()

    assert latest is not None
    assert latest["temperature_c"] == 91.0
    assert alerts[0]["code"] in {"machine_status", "overheating"}
