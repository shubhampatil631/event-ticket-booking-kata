import pytest

from app.core.security import PasswordHasher
from app.models import UserRole
from app.seed_admin import seed_admin_user
from tests.unit.test_auth_service import _InMemoryUserRepo


def test_seed_admin_creates_admin_when_missing() -> None:
    repo = _InMemoryUserRepo()
    hasher = PasswordHasher(rounds=4)

    admin, created = seed_admin_user(
        users=repo,
        hasher=hasher,
        name="Site Admin",
        email="Admin@Example.com",
        password="admin-password-123",
    )

    assert created is True
    assert admin.email == "admin@example.com"
    assert admin.role == UserRole.ADMIN
    assert hasher.verify("admin-password-123", admin.password_hash) is True


def test_seed_admin_is_idempotent() -> None:
    repo = _InMemoryUserRepo()
    hasher = PasswordHasher(rounds=4)

    first, created1 = seed_admin_user(
        users=repo,
        hasher=hasher,
        name="Site Admin",
        email="admin@example.com",
        password="admin-password-123",
    )
    second, created2 = seed_admin_user(
        users=repo,
        hasher=hasher,
        name="Site Admin",
        email="admin@example.com",
        password="admin-password-123",
    )

    assert created1 is True
    assert created2 is False
    assert first.id == second.id


def test_seed_admin_requires_email_and_password() -> None:
    repo = _InMemoryUserRepo()
    hasher = PasswordHasher(rounds=4)

    with pytest.raises(ValueError):
        seed_admin_user(users=repo, hasher=hasher, name="Admin", email="", password="secret")

    with pytest.raises(ValueError):
        seed_admin_user(users=repo, hasher=hasher, name="Admin", email="a@b.com", password="")
