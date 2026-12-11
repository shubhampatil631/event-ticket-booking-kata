from dataclasses import dataclass
from datetime import timedelta

import bcrypt
import jwt
from fastapi import status

from app.core.clock import Clock
from app.core.config import Settings
from app.core.errors import AppError
from app.models import UserRole


class PasswordHasher:
    def __init__(self, rounds: int = 12) -> None:
        self._rounds = rounds

    def hash(self, password: str) -> str:
        salt = bcrypt.gensalt(rounds=self._rounds)
        return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def verify(self, password: str, password_hash: str) -> bool:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


@dataclass(frozen=True)
class TokenPayload:
    user_id: int
    role: UserRole


def get_password_hasher() -> PasswordHasher:
    return PasswordHasher()


def create_access_token(
    *,
    user_id: int,
    role: UserRole,
    settings: Settings,
    clock: Clock,
) -> tuple[str, int]:
    now = clock.now()
    expires_in = settings.access_token_expire_minutes * 60
    exp = now + timedelta(seconds=expires_in)
    payload = {
        "sub": str(user_id),
        "role": role.value,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, expires_in


def decode_access_token(
    token: str,
    *,
    settings: Settings,
    clock: Clock,
) -> TokenPayload:
    try:
        # Verify exp against the injected Clock rather than wall time.
        raw = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            options={"verify_exp": False, "verify_iat": False},
        )
        exp = raw.get("exp")
        sub = raw.get("sub")
        role_raw = raw.get("role")
        if (
            not isinstance(exp, int)
            or exp <= int(clock.now().timestamp())
            or not isinstance(sub, str)
            or not isinstance(role_raw, str)
        ):
            raise AppError(
                message="Invalid or expired token",
                code="UNAUTHORIZED",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )
        user_id = int(sub)
        role = UserRole(role_raw)
    except AppError:
        raise
    except (jwt.PyJWTError, TypeError, ValueError) as exc:
        raise AppError(
            message="Invalid or expired token",
            code="UNAUTHORIZED",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ) from exc
    return TokenPayload(user_id=user_id, role=role)
