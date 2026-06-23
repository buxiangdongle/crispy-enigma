from __future__ import annotations

import argparse
import json
import math
import random
import time
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime

import paho.mqtt.client as mqtt

from iot_monitor.config import Settings
from iot_monitor.models import TelemetryPayload


@dataclass
class SimulatedMachine:
    device_id: str
    base_temperature: float
    base_vibration: float
    base_current: float
    base_rpm: int
    phase: float

    def sample(self, tick: int) -> TelemetryPayload:
        load_wave = math.sin((tick / 18.0) + self.phase)
        drift = max(0.0, (tick % 180) - 135) / 45.0
        temperature = (
            self.base_temperature + load_wave * 4.0 + drift * 14.0 + random.uniform(-0.8, 0.8)
        )
        vibration = (
            self.base_vibration
            + abs(load_wave) * 0.9
            + drift * 1.7
            + random.uniform(-0.12, 0.12)
        )
        current = self.base_current + load_wave * 1.8 + drift * 4.2 + random.uniform(-0.35, 0.35)
        rpm = int(self.base_rpm + load_wave * 120 + random.uniform(-30, 30))

        status = "normal"
        if temperature >= 90 or vibration >= 5 or current >= 20:
            status = "critical"
        elif temperature >= 80 or vibration >= 3.5 or current >= 15:
            status = "warning"

        return TelemetryPayload(
            timestamp=datetime.now(UTC),
            device_id=self.device_id,
            temperature_c=round(temperature, 2),
            vibration_g=round(max(vibration, 0.0), 3),
            current_a=round(max(current, 0.0), 2),
            rpm=max(rpm, 0),
            status=status,
        )


def build_machines(count: int) -> list[SimulatedMachine]:
    return [
        SimulatedMachine(
            device_id=f"press-{index + 1:02d}",
            base_temperature=61.0 + index * 2.5,
            base_vibration=1.1 + index * 0.18,
            base_current=9.2 + index * 0.7,
            base_rpm=1420 - index * 35,
            phase=index * 0.7,
        )
        for index in range(count)
    ]


def payload_to_json(payload: TelemetryPayload) -> str:
    data = payload.model_dump(mode="json")
    timestamp = str(data["timestamp"])
    data["timestamp"] = timestamp.replace("+00:00", "Z")
    return json.dumps(data, separators=(",", ":"))


def publish_loop(
    machines: Iterable[SimulatedMachine],
    host: str,
    port: int,
    rate_hz: float,
    print_only: bool,
) -> None:
    client: mqtt.Client | None = None
    if not print_only:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        client.connect(host, port, keepalive=30)
        client.loop_start()

    interval = 1.0 / rate_hz
    tick = 0
    try:
        while True:
            for machine in machines:
                payload = machine.sample(tick)
                topic = f"factory/line-1/{payload.device_id}/telemetry"
                message = payload_to_json(payload)
                if client:
                    client.publish(topic, message, qos=0)
                print(f"{topic} {message}", flush=True)
            tick += 1
            time.sleep(interval)
    finally:
        if client:
            client.loop_stop()
            client.disconnect()


def parse_args() -> argparse.Namespace:
    settings = Settings.from_env()
    parser = argparse.ArgumentParser(
        description="Publish simulated industrial telemetry over MQTT."
    )
    parser.add_argument("--devices", type=int, default=3, help="Number of simulated machines.")
    parser.add_argument("--rate-hz", type=float, default=1.0, help="Publish rate per device.")
    parser.add_argument("--mqtt-host", default=settings.mqtt_host)
    parser.add_argument("--mqtt-port", type=int, default=settings.mqtt_port)
    parser.add_argument("--print-only", action="store_true", help="Print payloads without MQTT.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.devices < 1:
        raise SystemExit("--devices must be at least 1")
    if args.rate_hz <= 0:
        raise SystemExit("--rate-hz must be greater than 0")

    publish_loop(
        build_machines(args.devices),
        host=args.mqtt_host,
        port=args.mqtt_port,
        rate_hz=args.rate_hz,
        print_only=args.print_only,
    )


if __name__ == "__main__":
    main()
