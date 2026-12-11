import os
import sys

from app.core.config import get_settings
from app.core.security import PasswordHasher
from app.db.session import create_db_engine, create_session_factory
from app.models import User, UserRole
from app.repositories.user_repository import SqlAlchemyUserRepository, UserRepositoryProtocol


def seed_admin_user(
    *,
    users: UserRepositoryProtocol,
    hasher: PasswordHasher,
    name: str,
    email: str,
    password: str,
) -> tuple[User, bool]:
    normalized_email = email.strip().lower()
    if not normalized_email or not password:
        raise ValueError("ADMIN_EMAIL and ADMIN_PASSWORD must be non-empty")

    existing = users.get_by_email(normalized_email)
    if existing is not None:
        return existing, False

    admin = users.create(
        name=name.strip() or "Admin",
        email=normalized_email,
        password_hash=hasher.hash(password),
        role=UserRole.ADMIN,
    )
    return admin, True


def main() -> int:
    name = os.environ.get("ADMIN_NAME", "Admin")
    email = os.environ.get("ADMIN_EMAIL", "")
    password = os.environ.get("ADMIN_PASSWORD", "")

    settings = get_settings()
    engine = create_db_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    try:
        with session_factory() as session:
            admin, created = seed_admin_user(
                users=SqlAlchemyUserRepository(session),
                hasher=PasswordHasher(),
                name=name,
                email=email,
                password=password,
            )
    finally:
        engine.dispose()

    action = "Created" if created else "Already exists"
    print(f"{action}: {admin.email} (id={admin.id})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
