from datetime import UTC, datetime, timedelta

import pytest

from app.core.config import Settings


class FrozenClock:
    def __init__(self, initial: datetime | None = None) -> None:
        self._now = initial or datetime(2026, 12, 15, 12, 0, 0, tzinfo=UTC)

    def now(self) -> datetime:
        return self._now

    def set(self, new_time: datetime) -> None:
        self._now = new_time

    def advance(self, **kwargs: float) -> datetime:
        self._now = self._now + timedelta(**kwargs)
        return self._now


@pytest.fixture(scope="session")
def test_settings() -> Settings:
    base = Settings()
    return Settings(
        database_url=base.test_database_url,
        test_database_url=base.test_database_url,
        jwt_secret="test-jwt-secret-at-least-32-bytes-long",
        jwt_algorithm="HS256",
        access_token_expire_minutes=60,
        db_pool_size=20,
        db_max_overflow=30,
        rate_limit_auth_requests=1000,
        rate_limit_book_requests=1000,
    )


@pytest.fixture
def frozen_clock() -> FrozenClock:
    return FrozenClock()
