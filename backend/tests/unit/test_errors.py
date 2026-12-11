from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import AppError, register_exception_handlers


class _Body(BaseModel):
    count: int


def _make_error_test_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/app-error")
    def trigger_app_error() -> None:
        raise AppError(
            message="Duplicate code",
            code="DUPLICATE_CODE",
            status_code=409,
            details={"field": "event_code"},
        )

    @app.post("/validate")
    def trigger_validation(body: _Body) -> dict[str, int]:
        return {"count": body.count}

    return app


def test_app_error_returns_standard_json_with_request_id() -> None:
    client = TestClient(_make_error_test_app())

    response = client.get("/app-error", headers={"X-Request-ID": "req-123"})

    assert response.status_code == 409
    assert response.headers["X-Request-ID"] == "req-123"
    assert response.json() == {
        "code": "DUPLICATE_CODE",
        "message": "Duplicate code",
        "details": {"field": "event_code"},
        "request_id": "req-123",
    }


def test_validation_error_returns_standard_json_and_generated_request_id() -> None:
    client = TestClient(_make_error_test_app())

    response = client.post("/validate", json={"count": "not-an-int"})

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["message"] == "Request validation failed"
    assert isinstance(body["details"], list)
    assert len(body["request_id"]) > 0
    assert response.headers["X-Request-ID"] == body["request_id"]
