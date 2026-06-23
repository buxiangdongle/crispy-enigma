# ESP32 Publisher Extension

This folder contains an optional ESP32 MQTT publisher example. The main project does not require hardware; this extension is only for a physical demo.

## Hardware

- ESP32 development board
- DHT22 temperature sensor or another temperature source
- Vibration sensor module, optional
- USB cable and 3.3 V wiring

## Arduino Libraries

- WiFi
- PubSubClient
- ArduinoJson

## Topic

```text
factory/line-1/esp32-01/telemetry
```

## Payload

The JSON shape must match the simulator payload:

```json
{
  "timestamp": "2026-06-23T08:30:00Z",
  "device_id": "esp32-01",
  "temperature_c": 32.5,
  "vibration_g": 0.4,
  "current_a": 1.2,
  "rpm": 0,
  "status": "normal"
}
```
