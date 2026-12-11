from fastapi import status

from app.core.clock import Clock
from app.core.errors import AppError
from app.models import Event
from app.repositories.event_repository import DuplicateEventCodeError, EventRepositoryProtocol
from app.schemas.event import EventCreateRequest


class EventService:
    def __init__(self, events: EventRepositoryProtocol, clock: Clock) -> None:
        self._events = events
        self._clock = clock

    def create_event(self, payload: EventCreateRequest) -> Event:
        if payload.event_datetime <= self._clock.now():
            raise AppError(
                message="Event date and time must be in the future",
                code="VALIDATION_ERROR",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )
        if self._events.get_by_code(payload.event_code) is not None:
            raise AppError(
                message=f"Event code '{payload.event_code.strip()}' already exists",
                code="EVENT_CODE_EXISTS",
                status_code=status.HTTP_409_CONFLICT,
            )
        try:
            return self._events.create(
                event_code=payload.event_code,
                name=payload.name,
                venue=payload.venue,
                category=payload.category.value,
                event_datetime=payload.event_datetime,
                ticket_price=payload.ticket_price,
                seats_available=payload.seats_available,
            )
        except DuplicateEventCodeError as exc:
            raise AppError(
                message=f"Event code '{payload.event_code.strip()}' already exists",
                code="EVENT_CODE_EXISTS",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc

    def list_upcoming(self, *, page: int, page_size: int) -> tuple[list[Event], int]:
        return self._events.list_upcoming(
            now=self._clock.now(),
            page=page,
            page_size=page_size,
        )
