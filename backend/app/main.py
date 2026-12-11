from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.core.clock import Clock, get_clock
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.db.session import create_db_engine, create_session_factory


def create_app(
    settings: Settings | None = None,
    clock: Clock | None = None,
) -> FastAPI:
    resolved_settings = settings or get_settings()
    app = FastAPI(title="Event Ticket Booking API", version="0.1.0")

    engine = create_db_engine(resolved_settings.database_url)
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.settings = resolved_settings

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
    app.include_router(health_router)
    return app


app = create_app()
