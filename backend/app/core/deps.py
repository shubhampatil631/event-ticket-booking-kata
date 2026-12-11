from typing import Annotated

from fastapi import Depends, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import PasswordHasher, decode_access_token
from app.db.session import get_db
from app.models import User, UserRole
from app.repositories.user_repository import SqlAlchemyUserRepository

_bearer_scheme = HTTPBearer(auto_error=False)


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_hasher(request: Request) -> PasswordHasher:
    hasher: PasswordHasher = request.app.state.password_hasher
    return hasher


def require_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_app_settings)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(
            message="Authentication required",
            code="UNAUTHORIZED",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    payload = decode_access_token(credentials.credentials, settings=settings, clock=clock)
    user = SqlAlchemyUserRepository(db).get_by_id(payload.user_id)
    if user is None:
        raise AppError(
            message="Invalid or expired token",
            code="UNAUTHORIZED",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )
    return user


def require_admin(user: Annotated[User, Depends(require_user)]) -> User:
    if user.role != UserRole.ADMIN:
        raise AppError(
            message="Admin privileges required",
            code="FORBIDDEN",
            status_code=status.HTTP_403_FORBIDDEN,
        )
    return user
