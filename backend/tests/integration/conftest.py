import os
import uuid
from collections.abc import Callable, Generator
from datetime import datetime, timedelta
from decimal import Decimal

import jwt
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from alembic import command
from app.core.config import Settings, get_settings
from app.core.security import PasswordHasher
from app.db.session import create_db_engine, create_session_factory
from app.main import create_app
from app.models import Event, User, UserRole
from tests.conftest import FrozenClock


@pytest.fixture(scope="session")
def db_engine(test_settings: Settings) -> Generator[Engine, None, None]:
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", test_settings.database_url)

    prev = os.environ.get("DATABASE_URL")
    os.environ["DATABASE_URL"] = test_settings.database_url
    get_settings.cache_clear()
    try:
        command.upgrade(alembic_cfg, "head")
    finally:
        if prev is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = prev
        get_settings.cache_clear()

    engine = create_db_engine(test_settings.database_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture(autouse=True)
def _clean_db(db_engine: Engine) -> Generator[None, None, None]:
    yield
    with db_engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE idempotency_keys, bookings, events, users "
                "RESTART IDENTITY CASCADE"
            )
        )


@pytest.fixture
def db_session(db_engine: Engine) -> Generator[Session, None, None]:
    factory = create_session_factory(db_engine)
    with factory() as session:
        yield session


@pytest.fixture
def client(test_settings: Settings, frozen_clock: FrozenClock) -> Generator[TestClient, None, None]:
    app = create_app(
        settings=test_settings,
        clock=frozen_clock,
        password_hasher=PasswordHasher(rounds=4),
    )
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def user_factory(db_session: Session) -> Callable[..., User]:
    def _create_user(
        *,
        name: str = "Test User",
        email: str | None = None,
        password_hash: str = "not-a-real-hash",
        role: UserRole = UserRole.USER,
    ) -> User:
        user = User(
            name=name,
            email=email or f"user-{uuid.uuid4().hex[:8]}@example.com",
            password_hash=password_hash,
            role=role,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _create_user


@pytest.fixture
def event_factory(db_session: Session, frozen_clock: FrozenClock) -> Callable[..., Event]:
    def _create_event(
        *,
        event_code: str | None = None,
        name: str = "Sample Concert",
        venue: str = "Main Hall",
        category: str = "concert",
        event_datetime: datetime | None = None,
        ticket_price: Decimal = Decimal("499.00"),
        seats_available: int = 100,
    ) -> Event:
        event = Event(
            event_code=event_code or f"EVT-{uuid.uuid4().hex[:6].upper()}",
            name=name,
            venue=venue,
            category=category,
            event_datetime=event_datetime or (frozen_clock.now() + timedelta(days=7)),
            ticket_price=ticket_price,
            seats_available=seats_available,
        )
        db_session.add(event)
        db_session.commit()
        db_session.refresh(event)
        return event

    return _create_event


def _make_auth_headers(user: User, settings: Settings, clock: FrozenClock) -> dict[str, str]:
    now = clock.now()
    payload = {
        "sub": str(user.id),
        "role": user.role.value,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def normal_user(user_factory: Callable[..., User]) -> User:
    return user_factory(name="Alice", email="alice@example.com", role=UserRole.USER)


@pytest.fixture
def admin_user(user_factory: Callable[..., User]) -> User:
    return user_factory(name="Admin", email="admin@example.com", role=UserRole.ADMIN)


@pytest.fixture
def user_headers(
    normal_user: User, test_settings: Settings, frozen_clock: FrozenClock
) -> dict[str, str]:
    return _make_auth_headers(normal_user, test_settings, frozen_clock)


@pytest.fixture
def admin_headers(
    admin_user: User, test_settings: Settings, frozen_clock: FrozenClock
) -> dict[str, str]:
    return _make_auth_headers(admin_user, test_settings, frozen_clock)
