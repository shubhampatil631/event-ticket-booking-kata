from datetime import UTC, datetime
from decimal import Decimal

from fastapi import status

from app.core.clock import Clock
from app.core.errors import AppError
from app.models import Event
from app.repositories.event_repository import DuplicateEventCodeError, EventRepositoryProtocol
from app.schemas.event import EventCreateRequest, EventUpdateRequest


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

    def search_upcoming(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Event], int]:
        norm_from = _to_utc(date_from)
        norm_to = _to_utc(date_to)
        if norm_from is not None and norm_to is not None and norm_from > norm_to:
            raise AppError(
                message="date_from must be before or equal to date_to",
                code="VALIDATION_ERROR",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )
        if min_price is not None and max_price is not None and min_price > max_price:
            raise AppError(
                message="min_price must be less than or equal to max_price",
                code="VALIDATION_ERROR",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )
        return self._events.search_upcoming(
            now=self._clock.now(),
            name=name,
            venue=venue,
            category=category,
            date_from=norm_from,
            date_to=norm_to,
            min_price=min_price,
            max_price=max_price,
            page=page,
            page_size=page_size,
        )

    def update_event(self, event_id: int, payload: EventUpdateRequest) -> Event:
        event = self._events.get_by_id(event_id)
        if event is None:
            raise AppError(
                message="Event not found",
                code="EVENT_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        now = self._clock.now()
        if event.event_datetime <= now:
            raise AppError(
                message="Cannot edit an event that has already started",
                code="EVENT_ALREADY_STARTED",
                status_code=status.HTTP_409_CONFLICT,
            )
        if payload.event_datetime is not None and payload.event_datetime <= now:
            raise AppError(
                message="Event date and time must be in the future",
                code="VALIDATION_ERROR",
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            )
        if payload.event_code is not None:
            new_code = payload.event_code.strip()
            existing = self._events.get_by_code(new_code)
            if existing is not None and existing.id != event.id:
                raise AppError(
                    message=f"Event code '{new_code}' already exists",
                    code="EVENT_CODE_EXISTS",
                    status_code=status.HTTP_409_CONFLICT,
                )
            event.event_code = new_code
        if payload.name is not None:
            event.name = payload.name.strip()
        if payload.venue is not None:
            event.venue = payload.venue.strip()
        if payload.category is not None:
            event.category = payload.category.value
        if payload.event_datetime is not None:
            event.event_datetime = payload.event_datetime
        if payload.ticket_price is not None:
            event.ticket_price = payload.ticket_price
        if payload.seats_available is not None:
            event.seats_available = payload.seats_available

        try:
            return self._events.save(event)
        except DuplicateEventCodeError as exc:
            raise AppError(
                message=f"Event code '{event.event_code}' already exists",
                code="EVENT_CODE_EXISTS",
                status_code=status.HTTP_409_CONFLICT,
            ) from exc

    def delete_event(self, event_id: int) -> None:
        event = self._events.get_by_id(event_id)
        if event is None:
            raise AppError(
                message="Event not found",
                code="EVENT_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if self._events.has_bookings(event_id):
            raise AppError(
                message="Cannot delete an event with existing bookings",
                code="EVENT_HAS_BOOKINGS",
                status_code=status.HTTP_409_CONFLICT,
            )
        self._events.delete(event)

    def add_seats(self, event_id: int, seats: int) -> Event:
        event = self._events.get_by_id(event_id)
        if event is None:
            raise AppError(
                message="Event not found",
                code="EVENT_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        event.seats_available += seats
        return self._events.save(event)


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)
