from fastapi import status

from app.core.clock import Clock
from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import PasswordHasher, create_access_token
from app.models import User, UserRole
from app.repositories.user_repository import UserRepositoryProtocol

# Precomputed dummy hash so unknown-email logins still spend bcrypt work.
_DUMMY_HASH = "$2b$04$abcdefghijklmnopqrstuuABCDEFGHIJKLMNOPQRSTUVWXYZ01234"


class AuthService:
    def __init__(
        self,
        users: UserRepositoryProtocol,
        hasher: PasswordHasher,
        settings: Settings,
        clock: Clock,
    ) -> None:
        self._users = users
        self._hasher = hasher
        self._settings = settings
        self._clock = clock

    def register(self, *, name: str, email: str, password: str) -> User:
        normalized_email = email.strip().lower()
        if self._users.get_by_email(normalized_email) is not None:
            raise AppError(
                message="An account with this email already exists",
                code="EMAIL_ALREADY_EXISTS",
                status_code=status.HTTP_409_CONFLICT,
            )
        password_hash = self._hasher.hash(password)
        return self._users.create(
            name=name,
            email=normalized_email,
            password_hash=password_hash,
            role=UserRole.USER,
        )

    def login(self, *, email: str, password: str) -> tuple[User, str, int]:
        normalized_email = email.strip().lower()
        user = self._users.get_by_email(normalized_email)
        if user is None:
            self._hasher.verify(password, _DUMMY_HASH)
            raise AppError(
                message="Invalid email or password",
                code="INVALID_CREDENTIALS",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        if not self._hasher.verify(password, user.password_hash):
            raise AppError(
                message="Invalid email or password",
                code="INVALID_CREDENTIALS",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        token, expires_in = create_access_token(
            user_id=user.id,
            role=user.role,
            settings=self._settings,
            clock=self._clock,
        )
        return user, token, expires_in
