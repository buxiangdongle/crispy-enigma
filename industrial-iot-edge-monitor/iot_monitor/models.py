from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MachineStatus = Literal["normal", "warning", "critical", "offline"]
AlertSeverity = Literal["warning", "critical"]


class TelemetryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: datetime
    device_id: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    temperature_c: float = Field(ge=-40.0, le=150.0)
    vibration_g: float = Field(ge=0.0, le=20.0)
    current_a: float = Field(ge=0.0, le=100.0)
    rpm: int = Field(ge=0, le=10000)
    status: MachineStatus = "normal"

    @field_validator("timestamp", mode="before")
    @classmethod
    def parse_zulu_timestamp(cls, value: object) -> object:
        if isinstance(value, str) and value.endswith("Z"):
            return value[:-1] + "+00:00"
        return value

    @field_validator("timestamp")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value

    def as_storage_tuple(self) -> tuple[str, str, float, float, float, int, str]:
        return (
            self.timestamp.isoformat(),
            self.device_id,
            self.temperature_c,
            self.vibration_g,
            self.current_a,
            self.rpm,
            self.status,
        )


class AlertEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int | None = None
    timestamp: datetime
    device_id: str
    severity: AlertSeverity
    code: str
    message: str
    value: float
    threshold: float

    @field_validator("timestamp", mode="before")
    @classmethod
    def parse_zulu_timestamp(cls, value: object) -> object:
        if isinstance(value, str) and value.endswith("Z"):
            return value[:-1] + "+00:00"
        return value

    def as_storage_tuple(self) -> tuple[str, str, str, str, str, float, float]:
        return (
            self.timestamp.isoformat(),
            self.device_id,
            self.severity,
            self.code,
            self.message,
            self.value,
            self.threshold,
        )


def telemetry_from_json(raw_payload: str | bytes) -> TelemetryPayload:
    if isinstance(raw_payload, bytes):
        raw_payload = raw_payload.decode("utf-8")
    return TelemetryPayload.model_validate(json.loads(raw_payload))
