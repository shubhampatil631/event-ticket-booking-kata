from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.deps import require_admin, require_user
from app.db.session import get_db
from app.models import Event, User
from app.repositories.event_repository import SqlAlchemyEventRepository
from app.schemas.event import (
    AddSeatsRequest,
    EventCreateRequest,
    EventResponse,
    EventUpdateRequest,
    PaginatedEventsResponse,
)
from app.services.event_service import EventService

router = APIRouter(prefix="/api/events", tags=["events"])


def _get_event_service(
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> EventService:
    return EventService(events=SqlAlchemyEventRepository(db), clock=clock)


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
def create_event(
    body: EventCreateRequest,
    _admin: Annotated[User, Depends(require_admin)],
    service: Annotated[EventService, Depends(_get_event_service)],
) -> Event:
    return service.create_event(body)


@router.get("", response_model=PaginatedEventsResponse)
def list_events(
    _user: Annotated[User, Depends(require_user)],
    service: Annotated[EventService, Depends(_get_event_service)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedEventsResponse:
    items, total = service.list_upcoming(page=page, page_size=page_size)
    return PaginatedEventsResponse(
        items=[EventResponse.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.get("/search", response_model=PaginatedEventsResponse)
def search_events(
    _user: Annotated[User, Depends(require_user)],
    service: Annotated[EventService, Depends(_get_event_service)],
    name: str | None = None,
    venue: str | None = None,
    category: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_price: Annotated[Decimal | None, Query(ge=Decimal("0"))] = None,
    max_price: Annotated[Decimal | None, Query(ge=Decimal("0"))] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedEventsResponse:
    items, total = service.search_upcoming(
        name=name,
        venue=venue,
        category=category,
        date_from=date_from,
        date_to=date_to,
        min_price=min_price,
        max_price=max_price,
        page=page,
        page_size=page_size,
    )
    return PaginatedEventsResponse(
        items=[EventResponse.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    body: EventUpdateRequest,
    _admin: Annotated[User, Depends(require_admin)],
    service: Annotated[EventService, Depends(_get_event_service)],
) -> Event:
    return service.update_event(event_id, body)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    _admin: Annotated[User, Depends(require_admin)],
    service: Annotated[EventService, Depends(_get_event_service)],
) -> None:
    service.delete_event(event_id)


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: int,
    body: AddSeatsRequest,
    _admin: Annotated[User, Depends(require_admin)],
    service: Annotated[EventService, Depends(_get_event_service)],
) -> Event:
    return service.add_seats(event_id, body.seats)
