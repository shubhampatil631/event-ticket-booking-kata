from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import Booking, BookingStatus, Event
from tests.conftest import FrozenClock


def test_concurrent_bookings_do_not_oversell(
    client: TestClient,
    user_factory: Callable[..., object],
    event_factory: Callable[..., Event],
    db_session: Session,
    test_settings: Settings,
    frozen_clock: FrozenClock,
) -> None:
    event = event_factory(
        seats_available=10,
        event_datetime=frozen_clock.now() + timedelta(days=3),
    )

    # Create a single normal user and mint a bearer token for 50 concurrent requests
    reg = client.post(
        "/api/auth/register",
        json={"name": "Load User", "email": "load@example.com", "password": "password123"},
    )
    assert reg.status_code == 201
    login = client.post(
        "/api/auth/login",
        json={"email": "load@example.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    def attempt_book(_i: int) -> int:
        resp = client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": 1},
            headers=headers,
        )
        return int(resp.status_code)

    with ThreadPoolExecutor(max_workers=20) as pool:
        statuses = list(pool.map(attempt_book, range(50)))

    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    confirmed_count = db_session.scalar(
        select(func.count())
        .select_from(Booking)
        .where(Booking.event_id == event.id, Booking.status == BookingStatus.CONFIRMED)
    )

    assert statuses.count(201) == 10, (
        f"Expected 10 successes, got {statuses.count(201)}: {statuses}"
    )
    assert statuses.count(409) == 40
    assert confirmed_count == 10
    assert refreshed is not None and refreshed.seats_available == 0


def test_concurrent_cancel_same_booking_returns_seats_once(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    db_session: Session,
) -> None:
    event = event_factory(seats_available=10)
    booked = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 4}, headers=user_headers
    ).json()

    def attempt_cancel(_i: int) -> int:
        return int(
            client.post(f"/api/bookings/{booked['id']}/cancel", headers=user_headers).status_code
        )

    with ThreadPoolExecutor(max_workers=10) as pool:
        statuses = list(pool.map(attempt_cancel, range(10)))

    assert statuses.count(200) == 1
    assert statuses.count(409) == 9
    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None and refreshed.seats_available == 10


def test_concurrent_cancel_vs_book_preserves_seat_invariant(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    db_session: Session,
) -> None:
    event = event_factory(seats_available=10)
    # Book 5 seats first (5 remaining), then concurrently cancel it while 10 bookers ask for 1 seat
    initial = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 5}, headers=user_headers
    ).json()

    def worker(i: int) -> int:
        if i == 0:
            return int(
                client.post(
                    f"/api/bookings/{initial['id']}/cancel", headers=user_headers
                ).status_code
            )
        return int(
            client.post(
                f"/api/events/{event.id}/book", json={"tickets": 1}, headers=user_headers
            ).status_code
        )

    with ThreadPoolExecutor(max_workers=11) as pool:
        statuses = list(pool.map(worker, range(11)))

    assert statuses[0] == 200
    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    confirmed_tickets = db_session.scalar(
        select(func.coalesce(func.sum(Booking.tickets), 0)).where(
            Booking.event_id == event.id, Booking.status == BookingStatus.CONFIRMED
        )
    )
    assert refreshed is not None and refreshed.seats_available >= 0
    assert confirmed_tickets is not None
    assert refreshed.seats_available + confirmed_tickets == 10
