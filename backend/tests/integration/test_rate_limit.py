from collections.abc import Callable

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.rate_limit import InMemoryFixedWindowLimiter
from app.core.security import PasswordHasher
from app.main import create_app
from app.models import Event, User
from tests.conftest import FrozenClock


def test_rate_limit_on_login_register_and_book_with_frozen_clock(
    test_settings: Settings,
    frozen_clock: FrozenClock,
    normal_user: User,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
) -> None:
    tight = Settings(
        database_url=test_settings.database_url,
        test_database_url=test_settings.test_database_url,
        jwt_secret=test_settings.jwt_secret,
        rate_limit_auth_requests=2,
        rate_limit_auth_window_seconds=60,
        rate_limit_book_requests=2,
        rate_limit_book_window_seconds=60,
    )
    app = create_app(
        settings=tight,
        clock=frozen_clock,
        password_hasher=PasswordHasher(rounds=4),
        rate_limiter=InMemoryFixedWindowLimiter(),
    )
    event = event_factory(seats_available=20)

    with TestClient(app) as c:
        # Register: 2 allowed, 3rd returns 429 with Retry-After
        assert (
            c.post(
                "/api/auth/register",
                json={"name": "A", "email": "a@example.com", "password": "password123"},
            ).status_code
            == 201
        )
        assert (
            c.post(
                "/api/auth/register",
                json={"name": "B", "email": "b@example.com", "password": "password123"},
            ).status_code
            == 201
        )
        limited_reg = c.post(
            "/api/auth/register",
            json={"name": "C", "email": "c@example.com", "password": "password123"},
        )
        assert limited_reg.status_code == 429
        assert limited_reg.json()["code"] == "RATE_LIMIT_EXCEEDED"
        assert int(limited_reg.headers["Retry-After"]) >= 1

        # Login: 2 allowed, 3rd returns 429
        for _ in range(2):
            c.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong"})
        assert (
            c.post(
                "/api/auth/login", json={"email": "a@example.com", "password": "wrong"}
            ).status_code
            == 429
        )

        # Book: 2 allowed, 3rd returns 429, then advances clock -> allowed again
        assert (
            c.post(f"/api/events/{event.id}/book", json={"tickets": 1}, headers=user_headers)
            .status_code
            == 201
        )
        assert (
            c.post(f"/api/events/{event.id}/book", json={"tickets": 1}, headers=user_headers)
            .status_code
            == 201
        )
        limited_book = c.post(
            f"/api/events/{event.id}/book", json={"tickets": 1}, headers=user_headers
        )
        assert limited_book.status_code == 429
        assert int(limited_book.headers["Retry-After"]) >= 1

        frozen_clock.advance(seconds=61)
        assert (
            c.post(f"/api/events/{event.id}/book", json={"tickets": 1}, headers=user_headers)
            .status_code
            == 201
        )
