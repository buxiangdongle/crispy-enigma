from fastapi.testclient import TestClient

from iot_monitor.api import create_app


def test_health_endpoint(tmp_path) -> None:
    app = create_app(str(tmp_path / "api.db"))
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
