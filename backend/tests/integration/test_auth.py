from collections.abc import Callable
from typing import Annotated, cast

from fastapi import APIRouter, Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.deps import require_admin, require_user
from app.models import User, UserRole
from tests.conftest import FrozenClock


def test_register_returns_user_without_password_hash(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "password123"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Alice"
    assert body["email"] == "alice@example.com"
    assert body["role"] == "user"
    assert "id" in body
    assert "password_hash" not in body
    assert "password" not in body


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    payload = {"name": "Alice", "email": "alice@example.com", "password": "password123"}
    assert client.post("/api/auth/register", json=payload).status_code == 201

    dup = client.post("/api/auth/register", json=payload)

    assert dup.status_code == 409
    body = dup.json()
    assert body["code"] == "EMAIL_ALREADY_EXISTS"
    assert "request_id" in body


def test_register_email_is_case_insensitive(client: TestClient) -> None:
    first = client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "Alice@Example.COM", "password": "password123"},
    )
    assert first.status_code == 201
    assert first.json()["email"] == "alice@example.com"

    second = client.post(
        "/api/auth/register",
        json={"name": "Alice Two", "email": "alice@example.com", "password": "password123"},
    )
    assert second.status_code == 409


def test_register_invalid_payloads_return_422(client: TestClient) -> None:
    bad_email = client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "not-an-email", "password": "password123"},
    )
    short_pw = client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "short"},
    )
    missing = client.post("/api/auth/register", json={"email": "alice@example.com"})

    for resp in (bad_email, short_pw, missing):
        assert resp.status_code == 422
        assert resp.json()["code"] == "VALIDATION_ERROR"


def test_register_ignores_client_supplied_role(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Mallory",
            "email": "mallory@example.com",
            "password": "password123",
            "role": "admin",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "user"


def test_login_returns_token_and_expiry(client: TestClient) -> None:
    client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "password123"},
    )

    response = client.post(
        "/api/auth/login",
        json={"email": "ALICE@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str) and len(body["access_token"]) > 10
    assert body["expires_in"] == 3600
    assert body["user"]["email"] == "alice@example.com"


def test_login_wrong_password_and_unknown_email_return_identical_401(
    client: TestClient,
) -> None:
    client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "password123"},
    )

    wrong_pw = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password"},
    )
    unknown = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "password123"},
    )

    assert wrong_pw.status_code == 401
    assert unknown.status_code == 401
    assert wrong_pw.json()["code"] == unknown.json()["code"] == "INVALID_CREDENTIALS"
    assert wrong_pw.json()["message"] == unknown.json()["message"]


def test_login_malformed_body_returns_422(client: TestClient) -> None:
    response = client.post("/api/auth/login", json={"email": "bad"})

    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_token_errors_return_401_standard_format(
    client: TestClient,
    user_headers: dict[str, str],
    frozen_clock: FrozenClock,
) -> None:
    # Missing token
    missing = client.get("/api/auth/me")
    # Wrong scheme
    wrong_scheme = client.get("/api/auth/me", headers={"Authorization": "Basic abc123"})
    # Tampered token
    tampered = client.get(
        "/api/auth/me",
        headers={"Authorization": f"{user_headers['Authorization']}tamper"},
    )
    # Expired token
    frozen_clock.advance(minutes=61)
    expired = client.get("/api/auth/me", headers=user_headers)

    for resp in (missing, wrong_scheme, tampered, expired):
        assert resp.status_code == 401
        body = resp.json()
        assert body["code"] == "UNAUTHORIZED"
        assert "message" in body
        assert "request_id" in body


def test_require_user_and_require_admin_guards(
    client: TestClient,
    user_headers: dict[str, str],
    admin_headers: dict[str, str],
    user_factory: Callable[..., User],
) -> None:
    probe = APIRouter()

    @probe.get("/_test/admin-only")
    def admin_only(admin: Annotated[User, Depends(require_admin)]) -> dict[str, str]:
        return {"role": admin.role.value}

    @probe.get("/_test/user-only")
    def user_only(user: Annotated[User, Depends(require_user)]) -> dict[str, str]:
        return {"role": user.role.value}

    cast(FastAPI, client.app).include_router(probe)

    assert client.get("/_test/user-only", headers=user_headers).status_code == 200
    assert client.get("/_test/user-only", headers=admin_headers).status_code == 200

    forbidden = client.get("/_test/admin-only", headers=user_headers)
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == "FORBIDDEN"

    allowed = client.get("/_test/admin-only", headers=admin_headers)
    assert allowed.status_code == 200
    assert allowed.json() == {"role": UserRole.ADMIN.value}
