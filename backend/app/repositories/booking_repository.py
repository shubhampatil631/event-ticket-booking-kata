from datetime import datetime
from decimal import Decimal
from typing import Protocol

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, Event


class BookingRepositoryProtocol(Protocol):
    def get_event(self, event_id: int) -> Event | None: ...
    def get_booking(self, booking_id: int) -> Booking | None: ...
    def list_user_bookings(self, user_id: int) -> list[tuple[Booking, Event]]: ...
    def reserve_seats(self, *, event_id: int, tickets: int) -> Decimal | None: ...
    def insert_booking(
        self,
        *,
        user_id: int,
        event_id: int,
        tickets: int,
        total_price: Decimal,
        booked_at: datetime,
    ) -> Booking: ...
    def mark_cancelled(self, *, booking_id: int) -> int | None: ...
    def release_seats(self, *, event_id: int, tickets: int) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...


class SqlAlchemyBookingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_event(self, event_id: int) -> Event | None:
        return self._session.get(Event, event_id)

    def get_booking(self, booking_id: int) -> Booking | None:
        return self._session.get(Booking, booking_id)

    def list_user_bookings(self, user_id: int) -> list[tuple[Booking, Event]]:
        stmt = (
            select(Booking, Event)
            .join(Event, Booking.event_id == Event.id)
            .where(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
        )
        return [(row[0], row[1]) for row in self._session.execute(stmt).all()]

    def reserve_seats(self, *, event_id: int, tickets: int) -> Decimal | None:
        stmt = (
            update(Event)
            .where(Event.id == event_id, Event.seats_available >= tickets)
            .values(seats_available=Event.seats_available - tickets)
            .returning(Event.ticket_price)
        )
        return self._session.scalar(stmt)

    def insert_booking(
        self,
        *,
        user_id: int,
        event_id: int,
        tickets: int,
        total_price: Decimal,
        booked_at: datetime,
    ) -> Booking:
        booking = Booking(
            user_id=user_id,
            event_id=event_id,
            tickets=tickets,
            total_price=total_price,
            booked_at=booked_at,
            status=BookingStatus.CONFIRMED,
        )
        self._session.add(booking)
        self._session.flush()
        return booking

    def mark_cancelled(self, *, booking_id: int) -> int | None:
        stmt = (
            update(Booking)
            .where(Booking.id == booking_id, Booking.status == BookingStatus.CONFIRMED)
            .values(status=BookingStatus.CANCELLED)
            .returning(Booking.tickets)
        )
        return self._session.scalar(stmt)

    def release_seats(self, *, event_id: int, tickets: int) -> None:
        stmt = (
            update(Event)
            .where(Event.id == event_id)
            .values(seats_available=Event.seats_available + tickets)
        )
        self._session.execute(stmt)

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()
