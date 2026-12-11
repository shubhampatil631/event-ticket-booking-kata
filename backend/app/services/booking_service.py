from decimal import Decimal

from fastapi import status

from app.core.clock import Clock
from app.core.errors import AppError
from app.models import Booking, BookingStatus, Event
from app.repositories.booking_repository import BookingRepositoryProtocol


class BookingService:
    def __init__(self, repo: BookingRepositoryProtocol, clock: Clock) -> None:
        self._repo = repo
        self._clock = clock

    def book_tickets(self, *, user_id: int, event_id: int, tickets: int) -> Booking:
        event = self._repo.get_event(event_id)
        if event is None:
            raise AppError(
                message="Event not found",
                code="EVENT_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )

        now = self._clock.now()
        if event.event_datetime <= now:
            raise AppError(
                message="Cannot book an event that has already started",
                code="EVENT_ALREADY_STARTED",
                status_code=status.HTTP_409_CONFLICT,
            )

        ticket_price = self._repo.reserve_seats(event_id=event_id, tickets=tickets)
        if ticket_price is None:
            self._repo.rollback()
            raise AppError(
                message="Not enough seats available",
                code="INSUFFICIENT_SEATS",
                status_code=status.HTTP_409_CONFLICT,
            )

        total_price = (ticket_price * Decimal(tickets)).quantize(Decimal("0.01"))
        booking = self._repo.insert_booking(
            user_id=user_id,
            event_id=event_id,
            tickets=tickets,
            total_price=total_price,
            booked_at=now,
        )
        self._repo.commit()
        return booking

    def list_my_bookings(self, *, user_id: int) -> list[tuple[Booking, Event, bool]]:
        now = self._clock.now()
        rows = self._repo.list_user_bookings(user_id)
        return [
            (
                booking,
                event,
                booking.status == BookingStatus.CONFIRMED and event.event_datetime > now,
            )
            for booking, event in rows
        ]

    def cancel_booking(self, *, user_id: int, booking_id: int) -> Booking:
        booking = self._repo.get_booking(booking_id)
        if booking is None:
            raise AppError(
                message="Booking not found",
                code="BOOKING_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if booking.user_id != user_id:
            raise AppError(
                message="You can only cancel your own bookings",
                code="FORBIDDEN",
                status_code=status.HTTP_403_FORBIDDEN,
            )
        if booking.status == BookingStatus.CANCELLED:
            raise AppError(
                message="Booking is already cancelled",
                code="BOOKING_ALREADY_CANCELLED",
                status_code=status.HTTP_409_CONFLICT,
            )

        event = self._repo.get_event(booking.event_id)
        if event is None:
            raise AppError(
                message="Event not found",
                code="EVENT_NOT_FOUND",
                status_code=status.HTTP_404_NOT_FOUND,
            )
        if event.event_datetime <= self._clock.now():
            raise AppError(
                message="Cannot cancel a booking after the event has started",
                code="EVENT_ALREADY_STARTED",
                status_code=status.HTTP_409_CONFLICT,
            )

        tickets = self._repo.mark_cancelled(booking_id=booking_id)
        if tickets is None:
            self._repo.rollback()
            raise AppError(
                message="Booking is already cancelled",
                code="BOOKING_ALREADY_CANCELLED",
                status_code=status.HTTP_409_CONFLICT,
            )

        self._repo.release_seats(event_id=booking.event_id, tickets=tickets)
        self._repo.commit()
        updated = self._repo.get_booking(booking_id)
        assert updated is not None
        return updated
