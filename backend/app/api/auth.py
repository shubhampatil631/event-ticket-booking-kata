from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.config import Settings
from app.core.deps import get_app_settings, get_hasher, require_user
from app.core.rate_limit import limit_auth
from app.core.security import PasswordHasher
from app.db.session import get_db
from app.models import User
from app.repositories.user_repository import SqlAlchemyUserRepository
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _get_auth_service(
    db: Annotated[Session, Depends(get_db)],
    hasher: Annotated[PasswordHasher, Depends(get_hasher)],
    settings: Annotated[Settings, Depends(get_app_settings)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> AuthService:
    return AuthService(
        users=SqlAlchemyUserRepository(db),
        hasher=hasher,
        settings=settings,
        clock=clock,
    )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_auth)],
)
def register(
    body: RegisterRequest,
    service: Annotated[AuthService, Depends(_get_auth_service)],
) -> User:
    return service.register(name=body.name, email=body.email, password=body.password)


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(limit_auth)])
def login(
    body: LoginRequest,
    service: Annotated[AuthService, Depends(_get_auth_service)],
) -> TokenResponse:
    user, token, expires_in = service.login(email=body.email, password=body.password)
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
def me(current_user: Annotated[User, Depends(require_user)]) -> User:
    return current_user
