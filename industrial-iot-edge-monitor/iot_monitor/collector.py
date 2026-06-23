from __future__ import annotations

import signal
import sys
import time

import paho.mqtt.client as mqtt
from pydantic import ValidationError

from iot_monitor.alerts import AlertEngine
from iot_monitor.config import Settings
from iot_monitor.models import telemetry_from_json
from iot_monitor.storage import SQLiteStore


def run_collector(settings: Settings) -> None:
    store = SQLiteStore(settings.database_path)
    alert_engine = AlertEngine()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    running = True

    def stop(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False
        client.disconnect()

    def on_connect(
        _client: mqtt.Client,
        _userdata: object,
        _flags: mqtt.ConnectFlags,
        reason_code: mqtt.ReasonCode,
        _properties: mqtt.Properties | None,
    ) -> None:
        if reason_code.is_failure:
            print(f"MQTT connection failed: {reason_code}", file=sys.stderr, flush=True)
            return
        client.subscribe(settings.mqtt_topic)
        print(f"Subscribed to {settings.mqtt_topic}", flush=True)

    def on_message(_client: mqtt.Client, _userdata: object, message: mqtt.MQTTMessage) -> None:
        try:
            payload = telemetry_from_json(message.payload)
        except (UnicodeDecodeError, ValidationError, ValueError) as exc:
            print(f"Invalid payload on {message.topic}: {exc}", file=sys.stderr, flush=True)
            return

        store.save_telemetry(payload)
        alerts = alert_engine.evaluate(payload)
        for alert in alerts:
            store.save_alert(alert)
            print(
                f"ALERT {alert.severity} {alert.device_id} {alert.code}: {alert.message}",
                flush=True,
            )
        print(
            f"Stored {payload.device_id} temp={payload.temperature_c:.1f}C "
            f"vib={payload.vibration_g:.2f}g current={payload.current_a:.1f}A",
            flush=True,
        )

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(settings.mqtt_host, settings.mqtt_port, keepalive=30)
    client.loop_start()

    try:
        while running:
            time.sleep(0.2)
    finally:
        client.loop_stop()


def main() -> None:
    run_collector(Settings.from_env())


if __name__ == "__main__":
    main()
