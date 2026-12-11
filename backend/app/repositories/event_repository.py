from datetime import datetime
from decimal import Decimal
from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Booking, Event


class DuplicateEventCodeError(Exception):
    pass


class EventRepositoryProtocol(Protocol):
    def get_by_id(self, event_id: int) -> Event | None: ...
    def get_by_code(self, event_code: str) -> Event | None: ...
    def create(
        self,
        *,
        event_code: str,
        name: str,
        venue: str,
        category: str,
        event_datetime: datetime,
        ticket_price: Decimal,
        seats_available: int,
    ) -> Event: ...
    def list_upcoming(
        self,
        *,
        now: datetime,
        page: int,
        page_size: int,
    ) -> tuple[list[Event], int]: ...
    def search_upcoming(
        self,
        *,
        now: datetime,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Event], int]: ...
    def has_bookings(self, event_id: int) -> bool: ...
    def save(self, event: Event) -> Event: ...
    def delete(self, event: Event) -> None: ...


class SqlAlchemyEventRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, event_id: int) -> Event | None:
        return self._session.get(Event, event_id)

    def get_by_code(self, event_code: str) -> Event | None:
        stmt = select(Event).where(Event.event_code == event_code.strip())
        return self._session.scalar(stmt)

    def create(
        self,
        *,
        event_code: str,
        name: str,
        venue: str,
        category: str,
        event_datetime: datetime,
        ticket_price: Decimal,
        seats_available: int,
    ) -> Event:
        event = Event(
            event_code=event_code.strip(),
            name=name.strip(),
            venue=venue.strip(),
            category=category,
            event_datetime=event_datetime,
            ticket_price=ticket_price,
            seats_available=seats_available,
        )
        self._session.add(event)
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise DuplicateEventCodeError from exc
        self._session.refresh(event)
        return event

    def list_upcoming(
        self,
        *,
        now: datetime,
        page: int,
        page_size: int,
    ) -> tuple[list[Event], int]:
        return self.search_upcoming(now=now, page=page, page_size=page_size)

    def search_upcoming(
        self,
        *,
        now: datetime,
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
        base = select(Event).where(Event.event_datetime > now)
        if name:
            base = base.where(Event.name.ilike(f"%{name.strip()}%"))
        if venue:
            base = base.where(Event.venue.ilike(f"%{venue.strip()}%"))
        if category:
            base = base.where(func.lower(Event.category) == category.strip().lower())
        if date_from is not None:
            base = base.where(Event.event_datetime >= date_from)
        if date_to is not None:
            base = base.where(Event.event_datetime <= date_to)
        if min_price is not None:
            base = base.where(Event.ticket_price >= min_price)
        if max_price is not None:
            base = base.where(Event.ticket_price <= max_price)

        total = self._session.scalar(select(func.count()).select_from(base.subquery())) or 0
        offset = (page - 1) * page_size
        items = list(
            self._session.scalars(
                base.order_by(Event.event_datetime.asc(), Event.id.asc())
                .offset(offset)
                .limit(page_size)
            )
        )
        return items, total

    def has_bookings(self, event_id: int) -> bool:
        stmt = select(Booking.id).where(Booking.event_id == event_id).limit(1)
        return self._session.scalar(stmt) is not None

    def save(self, event: Event) -> Event:
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise DuplicateEventCodeError from exc
        self._session.refresh(event)
        return event

    def delete(self, event: Event) -> None:
        self._session.delete(event)
        self._session.commit()
