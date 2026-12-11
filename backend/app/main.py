from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.bookings import router as bookings_router
from app.api.events import router as events_router
from app.api.health import router as health_router
from app.core.clock import Clock, get_clock
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import register_request_logging
from app.core.rate_limit import InMemoryFixedWindowLimiter, RateLimiterProtocol
from app.core.security import PasswordHasher
from app.db.session import create_db_engine, create_session_factory


def create_app(
    settings: Settings | None = None,
    clock: Clock | None = None,
    password_hasher: PasswordHasher | None = None,
    rate_limiter: RateLimiterProtocol | None = None,
) -> FastAPI:
    resolved_settings = settings or get_settings()
    app = FastAPI(title="Event Ticket Booking API", version="0.1.0")

    engine = create_db_engine(
        resolved_settings.database_url,
        pool_size=resolved_settings.db_pool_size,
        max_overflow=resolved_settings.db_max_overflow,
        statement_timeout_ms=resolved_settings.db_statement_timeout_ms,
    )
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.settings = resolved_settings
    app.state.password_hasher = password_hasher or PasswordHasher()
    app.state.rate_limiter = rate_limiter or InMemoryFixedWindowLimiter()

    if clock is not None:
        app.dependency_overrides[get_clock] = lambda: clock

    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)
    register_request_logging(app)
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(events_router)
    app.include_router(bookings_router)
    return app


app = create_app()
