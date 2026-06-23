# Architecture Notes

## Data Flow

The simulator publishes JSON telemetry to MQTT topics shaped like `factory/line-1/{device_id}/telemetry`. The collector subscribes to the wildcard topic `factory/line-1/+/telemetry`, validates every message with Pydantic, writes valid readings to SQLite, and evaluates alerts in the same process.

The FastAPI service reads from SQLite and serves both JSON endpoints and the static dashboard. The WebSocket endpoint polls the latest device state once per second, which keeps the implementation simple and reliable for a portfolio demo.

## Design Choices

- MQTT keeps the device-to-platform boundary realistic.
- SQLite avoids operational database setup while still showing persistence and query design.
- FastAPI gives typed API boundaries and simple local development.
- The simulator intentionally produces slow drift, wave-like load changes, and occasional warning or critical states.
- Alert logic is deterministic and covered by tests, which makes it easy to explain in interviews.

## Production Extensions

Reasonable next steps would be PostgreSQL or TimescaleDB, authentication, retained MQTT topics, Grafana dashboards, Prometheus metrics, and real ESP32 or STM32 firmware publishing to the same topic structure.
