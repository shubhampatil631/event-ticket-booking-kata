import pytest

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import PasswordHasher, create_access_token, decode_access_token
from app.models import UserRole
from tests.conftest import FrozenClock


def test_password_hasher_hashes_and_verifies() -> None:
    hasher = PasswordHasher(rounds=4)

    hashed = hasher.hash("super-secret-123")

    assert hashed != "super-secret-123"
    assert hashed.startswith("$2")
    assert hasher.verify("super-secret-123", hashed) is True
    assert hasher.verify("wrong-password", hashed) is False


def test_create_and_decode_access_token(test_settings: Settings, frozen_clock: FrozenClock) -> None:
    token, expires_in = create_access_token(
        user_id=42,
        role=UserRole.ADMIN,
        settings=test_settings,
        clock=frozen_clock,
    )

    assert expires_in == test_settings.access_token_expire_minutes * 60
    payload = decode_access_token(token, settings=test_settings, clock=frozen_clock)
    assert payload.user_id == 42
    assert payload.role == UserRole.ADMIN


def test_decode_expired_token_raises_401(
    test_settings: Settings, frozen_clock: FrozenClock
) -> None:
    token, _ = create_access_token(
        user_id=1,
        role=UserRole.USER,
        settings=test_settings,
        clock=frozen_clock,
    )
    frozen_clock.advance(minutes=test_settings.access_token_expire_minutes)

    with pytest.raises(AppError) as exc_info:
        decode_access_token(token, settings=test_settings, clock=frozen_clock)

    assert exc_info.value.status_code == 401
    assert exc_info.value.code == "UNAUTHORIZED"


def test_decode_tampered_token_raises_401(
    test_settings: Settings, frozen_clock: FrozenClock
) -> None:
    token, _ = create_access_token(
        user_id=1,
        role=UserRole.USER,
        settings=test_settings,
        clock=frozen_clock,
    )
    tampered = token[:-4] + "xxxx"

    with pytest.raises(AppError) as exc_info:
        decode_access_token(tampered, settings=test_settings, clock=frozen_clock)

    assert exc_info.value.status_code == 401
    assert exc_info.value.code == "UNAUTHORIZED"
