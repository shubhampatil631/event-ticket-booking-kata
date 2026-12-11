from datetime import UTC, datetime

import pytest

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import PasswordHasher
from app.models import User, UserRole
from app.services.auth_service import AuthService
from tests.conftest import FrozenClock


class _InMemoryUserRepo:
    def __init__(self) -> None:
        self._users: list[User] = []
        self._next_id = 1

    def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        return next((u for u in self._users if u.email == normalized), None)

    def get_by_id(self, user_id: int) -> User | None:
        return next((u for u in self._users if u.id == user_id), None)

    def create(
        self,
        *,
        name: str,
        email: str,
        password_hash: str,
        role: UserRole = UserRole.USER,
    ) -> User:
        user = User(
            id=self._next_id,
            name=name.strip(),
            email=email.strip().lower(),
            password_hash=password_hash,
            role=role,
            created_at=datetime(2026, 12, 15, 12, 0, tzinfo=UTC),
        )
        self._next_id += 1
        self._users.append(user)
        return user


def _make_service(test_settings: Settings, frozen_clock: FrozenClock) -> AuthService:
    return AuthService(
        users=_InMemoryUserRepo(),
        hasher=PasswordHasher(rounds=4),
        settings=test_settings,
        clock=frozen_clock,
    )


def test_service_register_normalizes_email_and_forces_user_role(
    test_settings: Settings, frozen_clock: FrozenClock
) -> None:
    svc = _make_service(test_settings, frozen_clock)

    user = svc.register(name=" Alice ", email="Alice@Example.COM", password="password123")

    assert user.email == "alice@example.com"
    assert user.name == "Alice"
    assert user.role == UserRole.USER


def test_service_register_duplicate_raises_409(
    test_settings: Settings, frozen_clock: FrozenClock
) -> None:
    svc = _make_service(test_settings, frozen_clock)
    svc.register(name="Alice", email="alice@example.com", password="password123")

    with pytest.raises(AppError) as exc_info:
        svc.register(name="Alice 2", email="ALICE@example.com", password="password123")

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "EMAIL_ALREADY_EXISTS"


def test_service_login_unknown_and_wrong_password_identical_401(
    test_settings: Settings, frozen_clock: FrozenClock
) -> None:
    svc = _make_service(test_settings, frozen_clock)
    svc.register(name="Alice", email="alice@example.com", password="password123")

    with pytest.raises(AppError) as unknown_exc:
        svc.login(email="nobody@example.com", password="password123")

    with pytest.raises(AppError) as wrong_pw_exc:
        svc.login(email="alice@example.com", password="wrong")

    assert unknown_exc.value.status_code == wrong_pw_exc.value.status_code == 401
    assert unknown_exc.value.code == wrong_pw_exc.value.code == "INVALID_CREDENTIALS"
    assert unknown_exc.value.message == wrong_pw_exc.value.message
