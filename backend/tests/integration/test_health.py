from fastapi.testclient import TestClient


def test_health_liveness_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_returns_ok_when_db_is_up(client: TestClient) -> None:
    response = client.get("/ready", headers={"X-Request-ID": "ready-1"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "ready-1"
    assert response.json() == {"status": "ready", "database": "ok"}
