# Industrial IoT Edge Monitor

Industrial IoT Edge Monitor is a simulation-ready factory monitoring project for embedded and automation portfolios. It simulates industrial machine telemetry, streams it over MQTT, stores validated readings in SQLite, detects operational alerts, and exposes a real-time FastAPI dashboard.

Kurzfassung auf Deutsch: Dieses Projekt zeigt ein industrielles IoT-Monitoring fuer Fertigung, Automatisierung und Edge-Systeme. Es verbindet MQTT, Embedded-nahe Telemetrie, Datenvalidierung, Alarmierung, API-Design, Docker und Tests in einem kompakten Engineering-Projekt.

## Why This Project Matters

German manufacturing, automation, automotive, and energy companies often look for engineers who can connect embedded devices with reliable software systems. This project demonstrates:

- Embedded-style telemetry modeling without requiring hardware.
- MQTT communication used in industrial and edge deployments.
- Data validation, storage, and alerting logic.
- API and dashboard development for operational monitoring.
- Dockerized local deployment and automated tests.

## Architecture

```mermaid
flowchart LR
    S["Machine simulator"] -->|MQTT telemetry| B["Mosquitto broker"]
    B --> C["Python collector"]
    C --> D[("SQLite database")]
    C --> A["Alert engine"]
    A --> D
    D --> API["FastAPI service"]
    API --> UI["Dashboard"]
```

MQTT topic:

```text
factory/line-1/{device_id}/telemetry
```

Telemetry payload:

```json
{
  "timestamp": "2026-06-23T08:30:00Z",
  "device_id": "press-01",
  "temperature_c": 72.4,
  "vibration_g": 1.8,
  "current_a": 11.2,
  "rpm": 1450,
  "status": "normal"
}
```

## Quick Start With Docker

```bash
docker compose up --build
```

Then open:

```text
http://localhost:8000
```

Docker Compose starts:

- `mqtt`: Eclipse Mosquitto broker.
- `collector`: MQTT subscriber, validator, storage writer, alert evaluator.
- `simulator`: factory machine telemetry generator.
- `api`: FastAPI service and dashboard.

## Local Python Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```

Start the API:

```bash
uvicorn iot_monitor.api:app --reload
```

Run the simulator in print-only mode:

```bash
python -m iot_monitor.simulator --devices 3 --rate-hz 1 --print-only
```

Run against a local MQTT broker:

```bash
python -m iot_monitor.collector
python -m iot_monitor.simulator --devices 3 --rate-hz 1
```

## Public API

```text
GET /health
GET /api/devices
GET /api/devices/{device_id}/latest
GET /api/alerts
WS  /ws/telemetry
```

Example:

```bash
curl http://localhost:8000/api/devices
```

## Project Structure

```text
iot_monitor/
  alerts.py       Alert rules and trend detection
  api.py          FastAPI app and dashboard routes
  collector.py    MQTT subscriber and storage writer
  config.py       Environment-based settings
  models.py       Telemetry and alert schemas
  simulator.py    Industrial machine telemetry simulator
  storage.py      SQLite persistence layer
  static/         Dashboard UI
tests/            Pytest coverage for core behavior
firmware/esp32/   Optional hardware publisher example
docs/             Architecture and design notes
```

## Configuration

Environment variables:

```text
MQTT_HOST=localhost
MQTT_PORT=1883
MQTT_TOPIC=factory/line-1/+/telemetry
DATABASE_PATH=data/iot_monitor.db
API_HOST=0.0.0.0
API_PORT=8000
```

## Testing

```bash
pytest
```

The test suite covers:

- Telemetry validation.
- Alert thresholds and trend detection.
- SQLite storage and latest-device queries.
- FastAPI health endpoint.

## Optional ESP32 Extension

The `firmware/esp32` folder contains an Arduino-style ESP32 publisher example. It is optional; the main project is fully runnable in simulation mode.

## License

MIT
