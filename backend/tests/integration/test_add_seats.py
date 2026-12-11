from collections.abc import Callable
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, Event, User
from tests.conftest import FrozenClock


def test_add_seats_success_and_with_existing_bookings(
    client: TestClient,
    admin_headers: dict[str, str],
    normal_user: User,
    event_factory: Callable[..., Event],
    db_session: Session,
    frozen_clock: FrozenClock,
) -> None:
    event = event_factory(seats_available=10)
    db_session.add(
        Booking(
            user_id=normal_user.id,
            event_id=event.id,
            tickets=3,
            total_price=Decimal("1497.00"),
            booked_at=frozen_clock.now(),
            status=BookingStatus.CONFIRMED,
        )
    )
    db_session.commit()

    resp = client.post(
        f"/api/events/{event.id}/add-seats",
        json={"seats": 50},
        headers=admin_headers,
    )

    assert resp.status_code == 200
    assert resp.json()["seats_available"] == 60


def test_add_seats_requires_admin_and_validates_payload(
    client: TestClient,
    user_headers: dict[str, str],
    admin_headers: dict[str, str],
    event_factory: Callable[..., Event],
) -> None:
    event = event_factory(seats_available=10)

    assert client.post(f"/api/events/{event.id}/add-seats", json={"seats": 5}).status_code == 401
    assert (
        client.post(
            f"/api/events/{event.id}/add-seats", json={"seats": 5}, headers=user_headers
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/events/99999/add-seats", json={"seats": 5}, headers=admin_headers
        ).status_code
        == 404
    )

    for bad in (0, -3, 1.5, "5", True, None):
        resp = client.post(
            f"/api/events/{event.id}/add-seats",
            json={"seats": bad},
            headers=admin_headers,
        )
        assert resp.status_code == 422, f"Expected 422 for seats={bad!r}, got {resp.status_code}"

    missing = client.post(
        f"/api/events/{event.id}/add-seats", json={}, headers=admin_headers
    )
    assert missing.status_code == 422
