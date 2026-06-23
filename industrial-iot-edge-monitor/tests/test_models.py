from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from iot_monitor.models import TelemetryPayload, telemetry_from_json
from iot_monitor.simulator import payload_to_json


def test_telemetry_payload_accepts_zulu_timestamp() -> None:
    payload = telemetry_from_json(
        b"""
        {
          "timestamp": "2026-06-23T08:30:00Z",
          "device_id": "press-01",
          "temperature_c": 72.4,
          "vibration_g": 1.8,
          "current_a": 11.2,
          "rpm": 1450,
          "status": "normal"
        }
        """
    )

    assert payload.device_id == "press-01"
    assert payload.timestamp.tzinfo is not None


def test_telemetry_rejects_out_of_range_temperature() -> None:
    with pytest.raises(ValidationError):
        TelemetryPayload(
            timestamp=datetime.now(UTC),
            device_id="press-01",
            temperature_c=200.0,
            vibration_g=1.0,
            current_a=4.0,
            rpm=1000,
        )


def test_simulator_json_roundtrip() -> None:
    payload = TelemetryPayload(
        timestamp=datetime(2026, 6, 23, 8, 30, tzinfo=UTC),
        device_id="press-01",
        temperature_c=72.4,
        vibration_g=1.8,
        current_a=11.2,
        rpm=1450,
        status="normal",
    )

    decoded = telemetry_from_json(payload_to_json(payload))

    assert decoded == payload
