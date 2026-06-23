from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from iot_monitor.config import Settings
from iot_monitor.storage import SQLiteStore

STATIC_DIR = Path(__file__).with_name("static")


def create_app(database_path: str | None = None) -> FastAPI:
    settings = Settings.from_env()
    store = SQLiteStore(database_path or settings.database_path)
    app = FastAPI(
        title="Industrial IoT Edge Monitor",
        version="0.1.0",
        description="Real-time dashboard and API for simulated industrial machine telemetry.",
    )
    app.state.store = store

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/")
    def dashboard() -> FileResponse:
        return FileResponse(STATIC_DIR / "dashboard.html")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/devices")
    def devices() -> list[dict[str, object]]:
        return app.state.store.latest_by_device()

    @app.get("/api/devices/{device_id}/latest")
    def latest_device(device_id: str) -> dict[str, object]:
        device = app.state.store.latest_for_device(device_id)
        if device is None:
            raise HTTPException(status_code=404, detail="device not found")
        return device

    @app.get("/api/devices/{device_id}/history")
    def device_history(device_id: str, limit: int = 120) -> list[dict[str, object]]:
        return app.state.store.history_for_device(device_id, max(1, min(limit, 500)))

    @app.get("/api/alerts")
    def alerts(limit: int = 50) -> list[dict[str, object]]:
        return app.state.store.recent_alerts(max(1, min(limit, 200)))

    @app.websocket("/ws/telemetry")
    async def telemetry_socket(websocket: WebSocket) -> None:
        await websocket.accept()
        try:
            while True:
                await websocket.send_json(
                    {
                        "devices": app.state.store.latest_by_device(),
                        "alerts": app.state.store.recent_alerts(10),
                    }
                )
                await asyncio.sleep(1.0)
        except WebSocketDisconnect:
            return

    return app


app = create_app()
