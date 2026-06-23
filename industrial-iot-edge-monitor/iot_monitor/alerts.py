from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from statistics import mean

from iot_monitor.models import AlertEvent, TelemetryPayload


@dataclass(frozen=True)
class Threshold:
    code: str
    field_name: str
    warning: float
    critical: float
    unit: str


THRESHOLDS = (
    Threshold("overheating", "temperature_c", 80.0, 90.0, "C"),
    Threshold("high_vibration", "vibration_g", 3.5, 5.0, "g"),
    Threshold("overcurrent", "current_a", 15.0, 20.0, "A"),
)


class AlertEngine:
    def __init__(self, history_size: int = 8) -> None:
        self.history: dict[str, deque[TelemetryPayload]] = defaultdict(
            lambda: deque(maxlen=history_size)
        )

    def evaluate(self, payload: TelemetryPayload) -> list[AlertEvent]:
        alerts: list[AlertEvent] = []

        for threshold in THRESHOLDS:
            value = float(getattr(payload, threshold.field_name))
            if value >= threshold.critical:
                alerts.append(
                    self._make_alert(
                        payload,
                        "critical",
                        threshold.code,
                        value,
                        threshold.critical,
                        f"{threshold.code.replace('_', ' ')} reached {value:.1f} {threshold.unit}",
                    )
                )
            elif value >= threshold.warning:
                alerts.append(
                    self._make_alert(
                        payload,
                        "warning",
                        threshold.code,
                        value,
                        threshold.warning,
                        f"{threshold.code.replace('_', ' ')} reached {value:.1f} {threshold.unit}",
                    )
                )

        if payload.status in {"critical", "offline"}:
            alerts.append(
                self._make_alert(
                    payload,
                    "critical",
                    "machine_status",
                    1.0,
                    1.0,
                    f"machine reported {payload.status} status",
                )
            )

        self.history[payload.device_id].append(payload)
        alerts.extend(self._trend_alerts(payload.device_id))
        return alerts

    def _trend_alerts(self, device_id: str) -> list[AlertEvent]:
        readings = list(self.history[device_id])
        if len(readings) < 5:
            return []

        recent = readings[-5:]
        temperatures = [item.temperature_c for item in recent]
        vibrations = [item.vibration_g for item in recent]
        last = recent[-1]
        alerts: list[AlertEvent] = []

        if temperatures == sorted(temperatures) and temperatures[-1] >= 70.0:
            alerts.append(
                self._make_alert(
                    last,
                    "warning",
                    "rising_temperature_trend",
                    temperatures[-1],
                    70.0,
                    "temperature has increased over the last five samples",
                )
            )

        vibration_average = mean(vibrations)
        if vibration_average >= 4.0:
            alerts.append(
                self._make_alert(
                    last,
                    "warning",
                    "vibration_trend",
                    vibration_average,
                    4.0,
                    "average vibration is elevated over the last five samples",
                )
            )

        return alerts

    @staticmethod
    def _make_alert(
        payload: TelemetryPayload,
        severity: str,
        code: str,
        value: float,
        threshold: float,
        message: str,
    ) -> AlertEvent:
        return AlertEvent(
            timestamp=payload.timestamp,
            device_id=payload.device_id,
            severity=severity,  # type: ignore[arg-type]
            code=code,
            message=message,
            value=value,
            threshold=threshold,
        )
