from __future__ import annotations

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from iot_monitor.models import AlertEvent, TelemetryPayload


class SQLiteStore:
    def __init__(self, database_path: str) -> None:
        self.database_path = database_path
        parent = Path(database_path).parent
        if str(parent) not in {"", "."}:
            parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def init_schema(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    device_id TEXT NOT NULL,
                    temperature_c REAL NOT NULL,
                    vibration_g REAL NOT NULL,
                    current_a REAL NOT NULL,
                    rpm INTEGER NOT NULL,
                    status TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_telemetry_device_time
                ON telemetry (device_id, timestamp DESC);

                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    device_id TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    code TEXT NOT NULL,
                    message TEXT NOT NULL,
                    value REAL NOT NULL,
                    threshold REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_alerts_time
                ON alerts (timestamp DESC);
                """
            )

    def save_telemetry(self, payload: TelemetryPayload) -> int:
        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO telemetry (
                    timestamp, device_id, temperature_c, vibration_g, current_a, rpm, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                payload.as_storage_tuple(),
            )
            return int(cursor.lastrowid)

    def save_alert(self, alert: AlertEvent) -> int:
        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO alerts (
                    timestamp, device_id, severity, code, message, value, threshold
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                alert.as_storage_tuple(),
            )
            return int(cursor.lastrowid)

    def latest_by_device(self) -> list[dict[str, object]]:
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT t.*
                FROM telemetry t
                INNER JOIN (
                    SELECT device_id, MAX(timestamp) AS max_timestamp
                    FROM telemetry
                    GROUP BY device_id
                ) latest
                ON t.device_id = latest.device_id AND t.timestamp = latest.max_timestamp
                ORDER BY t.device_id
                """
            ).fetchall()
        return [self._telemetry_row_to_dict(row) for row in rows]

    def latest_for_device(self, device_id: str) -> dict[str, object] | None:
        with self.connect() as connection:
            row = connection.execute(
                """
                SELECT *
                FROM telemetry
                WHERE device_id = ?
                ORDER BY timestamp DESC
                LIMIT 1
                """,
                (device_id,),
            ).fetchone()
        return self._telemetry_row_to_dict(row) if row else None

    def history_for_device(self, device_id: str, limit: int = 120) -> list[dict[str, object]]:
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM telemetry
                WHERE device_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (device_id, limit),
            ).fetchall()
        return [self._telemetry_row_to_dict(row) for row in reversed(rows)]

    def recent_alerts(self, limit: int = 50) -> list[dict[str, object]]:
        with self.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM alerts
                ORDER BY timestamp DESC, id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [self._alert_row_to_dict(row) for row in rows]

    @staticmethod
    def _telemetry_row_to_dict(row: sqlite3.Row) -> dict[str, object]:
        return {
            "id": row["id"],
            "timestamp": _normalize_timestamp(row["timestamp"]),
            "device_id": row["device_id"],
            "temperature_c": row["temperature_c"],
            "vibration_g": row["vibration_g"],
            "current_a": row["current_a"],
            "rpm": row["rpm"],
            "status": row["status"],
        }

    @staticmethod
    def _alert_row_to_dict(row: sqlite3.Row) -> dict[str, object]:
        return {
            "id": row["id"],
            "timestamp": _normalize_timestamp(row["timestamp"]),
            "device_id": row["device_id"],
            "severity": row["severity"],
            "code": row["code"],
            "message": row["message"],
            "value": row["value"],
            "threshold": row["threshold"],
        }


def _normalize_timestamp(value: str) -> str:
    parsed = datetime.fromisoformat(value)
    return parsed.isoformat().replace("+00:00", "Z")


def reset_database(database_path: str) -> None:
    if os.path.exists(database_path):
        os.remove(database_path)
    SQLiteStore(database_path)
