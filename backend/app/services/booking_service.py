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

        if tickets > event.seats_available:
            raise AppError(
                message=f"Only {event.seats_available} seats available",
                code="INSUFFICIENT_SEATS",
                status_code=status.HTTP_409_CONFLICT,
            )

        event.seats_available -= tickets
        total_price = (event.ticket_price * Decimal(tickets)).quantize(Decimal("0.01"))
        return self._repo.create_booking(
            user_id=user_id,
            event=event,
            tickets=tickets,
            total_price=total_price,
            booked_at=now,
        )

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
