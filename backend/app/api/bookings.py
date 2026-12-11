from typing import Annotated

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.deps import require_user
from app.core.rate_limit import limit_book
from app.db.session import get_db
from app.models import Booking, User
from app.repositories.booking_repository import SqlAlchemyBookingRepository
from app.schemas.booking import (
    BookingEventSummary,
    BookingResponse,
    BookTicketsRequest,
    MyBookingResponse,
)
from app.services.booking_service import BookingService

router = APIRouter(prefix="/api", tags=["bookings"])


def _get_booking_service(
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> BookingService:
    return BookingService(repo=SqlAlchemyBookingRepository(db), clock=clock)


@router.post(
    "/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(limit_book)],
)
def book_tickets(
    event_id: int,
    body: BookTicketsRequest,
    current_user: Annotated[User, Depends(require_user)],
    service: Annotated[BookingService, Depends(_get_booking_service)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key", max_length=128)] = None,
) -> Booking:
    return service.book_tickets(
        user_id=current_user.id,
        event_id=event_id,
        tickets=body.tickets,
        idempotency_key=idempotency_key,
    )


@router.get("/bookings/me", response_model=list[MyBookingResponse])
def my_bookings(
    current_user: Annotated[User, Depends(require_user)],
    service: Annotated[BookingService, Depends(_get_booking_service)],
) -> list[MyBookingResponse]:
    rows = service.list_my_bookings(user_id=current_user.id)
    return [
        MyBookingResponse(
            id=booking.id,
            user_id=booking.user_id,
            event_id=booking.event_id,
            tickets=booking.tickets,
            total_price=booking.total_price,
            booked_at=booking.booked_at,
            status=booking.status,
            event=BookingEventSummary.model_validate(event),
            cancellable=cancellable,
        )
        for booking, event, cancellable in rows
    ]


@router.post("/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: int,
    current_user: Annotated[User, Depends(require_user)],
    service: Annotated[BookingService, Depends(_get_booking_service)],
) -> Booking:
    return service.cancel_booking(user_id=current_user.id, booking_id=booking_id)
