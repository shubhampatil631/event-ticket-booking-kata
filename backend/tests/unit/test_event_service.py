from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from app.core.errors import AppError
from app.models import Event
from app.schemas.event import EventCategory, EventCreateRequest, EventUpdateRequest
from app.services.event_service import EventService
from tests.conftest import FrozenClock


class _InMemoryEventRepo:
    def __init__(self) -> None:
        self.events: list[Event] = []
        self.booked_event_ids: set[int] = set()
        self._next_id = 1

    def get_by_id(self, event_id: int) -> Event | None:
        return next((e for e in self.events if e.id == event_id), None)

    def get_by_code(self, event_code: str) -> Event | None:
        code = event_code.strip()
        return next((e for e in self.events if e.event_code == code), None)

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
        now = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
        event = Event(
            id=self._next_id,
            event_code=event_code.strip(),
            name=name.strip(),
            venue=venue.strip(),
            category=category,
            event_datetime=event_datetime,
            ticket_price=ticket_price,
            seats_available=seats_available,
            created_at=now,
            updated_at=now,
        )
        self._next_id += 1
        self.events.append(event)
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
        filtered = [e for e in self.events if e.event_datetime > now]
        if name:
            filtered = [e for e in filtered if name.strip().lower() in e.name.lower()]
        if venue:
            filtered = [e for e in filtered if venue.strip().lower() in e.venue.lower()]
        if category:
            filtered = [e for e in filtered if e.category.lower() == category.strip().lower()]
        if date_from is not None:
            filtered = [e for e in filtered if e.event_datetime >= date_from]
        if date_to is not None:
            filtered = [e for e in filtered if e.event_datetime <= date_to]
        if min_price is not None:
            filtered = [e for e in filtered if e.ticket_price >= min_price]
        if max_price is not None:
            filtered = [e for e in filtered if e.ticket_price <= max_price]
        filtered.sort(key=lambda e: (e.event_datetime, e.id))
        offset = (page - 1) * page_size
        return filtered[offset : offset + page_size], len(filtered)

    def has_bookings(self, event_id: int) -> bool:
        return event_id in self.booked_event_ids

    def save(self, event: Event) -> Event:
        return event

    def delete(self, event: Event) -> None:
        self.events.remove(event)


def test_event_service_create_and_duplicate_code(frozen_clock: FrozenClock) -> None:
    repo = _InMemoryEventRepo()
    svc = EventService(repo, frozen_clock)
    payload = EventCreateRequest(
        event_code="EVT-1",
        name="Concert",
        venue="Hall",
        category=EventCategory.CONCERT,
        event_datetime=frozen_clock.now() + timedelta(days=5),
        ticket_price=Decimal("500.00"),
        seats_available=50,
    )

    created = svc.create_event(payload)
    assert created.id == 1

    with pytest.raises(AppError) as exc:
        svc.create_event(payload)
    assert exc.value.status_code == 409
    assert exc.value.code == "EVENT_CODE_EXISTS"


def test_event_service_update_and_delete_rules(frozen_clock: FrozenClock) -> None:
    repo = _InMemoryEventRepo()
    svc = EventService(repo, frozen_clock)
    e1 = svc.create_event(
        EventCreateRequest(
            event_code="E1",
            name="One",
            venue="V1",
            category=EventCategory.SPORTS,
            event_datetime=frozen_clock.now() + timedelta(days=5),
            ticket_price=Decimal("100.00"),
            seats_available=10,
        )
    )
    svc.create_event(
        EventCreateRequest(
            event_code="E2",
            name="Two",
            venue="V2",
            category=EventCategory.THEATRE,
            event_datetime=frozen_clock.now() + timedelta(days=6),
            ticket_price=Decimal("200.00"),
            seats_available=20,
        )
    )

    # Duplicate code on update -> 409
    with pytest.raises(AppError) as dup_exc:
        svc.update_event(e1.id, EventUpdateRequest(event_code="E2"))
    assert dup_exc.value.status_code == 409

    # Keeping own code works
    updated = svc.update_event(e1.id, EventUpdateRequest(event_code="E1", name="One Updated"))
    assert updated.name == "One Updated"

    # Delete blocked if bookings exist
    repo.booked_event_ids.add(e1.id)
    with pytest.raises(AppError) as del_exc:
        svc.delete_event(e1.id)
    assert del_exc.value.status_code == 409

    repo.booked_event_ids.remove(e1.id)
    svc.delete_event(e1.id)
    assert repo.get_by_id(e1.id) is None
