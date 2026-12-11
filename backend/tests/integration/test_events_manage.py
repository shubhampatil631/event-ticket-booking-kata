from collections.abc import Callable
from datetime import timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, Event, User
from tests.conftest import FrozenClock


def test_update_event_success_and_keeping_own_code(
    client: TestClient,
    admin_headers: dict[str, str],
    event_factory: Callable[..., Event],
) -> None:
    event = event_factory(event_code="EVT-100", name="Old Name", seats_available=50)

    resp = client.put(
        f"/api/events/{event.id}",
        json={"event_code": "EVT-100", "name": "New Name", "seats_available": 30},
        headers=admin_headers,
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["event_code"] == "EVT-100"
    assert body["name"] == "New Name"
    assert body["seats_available"] == 30


def test_update_event_auth_404_and_duplicate_code_409(
    client: TestClient,
    user_headers: dict[str, str],
    admin_headers: dict[str, str],
    event_factory: Callable[..., Event],
) -> None:
    e1 = event_factory(event_code="CODE-1")
    event_factory(event_code="CODE-2")

    forbidden = client.put(f"/api/events/{e1.id}", json={"name": "X"}, headers=user_headers)
    assert forbidden.status_code == 403
    missing = client.put("/api/events/99999", json={"name": "X"}, headers=admin_headers)
    assert missing.status_code == 404

    dup = client.put(
        f"/api/events/{e1.id}",
        json={"event_code": "CODE-2"},
        headers=admin_headers,
    )
    assert dup.status_code == 409
    assert dup.json()["code"] == "EVENT_CODE_EXISTS"


def test_update_past_event_or_moving_to_past_rejected(
    client: TestClient,
    admin_headers: dict[str, str],
    event_factory: Callable[..., Event],
    frozen_clock: FrozenClock,
) -> None:
    past = event_factory(event_datetime=frozen_clock.now() - timedelta(hours=1))
    future = event_factory(event_datetime=frozen_clock.now() + timedelta(days=5))

    past_resp = client.put(f"/api/events/{past.id}", json={"name": "Edit"}, headers=admin_headers)
    assert past_resp.status_code == 409
    assert past_resp.json()["code"] == "EVENT_ALREADY_STARTED"

    move_past = client.put(
        f"/api/events/{future.id}",
        json={"event_datetime": (frozen_clock.now() - timedelta(minutes=1)).isoformat()},
        headers=admin_headers,
    )
    assert move_past.status_code == 422


def test_delete_event_success_and_404(
    client: TestClient,
    admin_headers: dict[str, str],
    event_factory: Callable[..., Event],
) -> None:
    event = event_factory()

    assert client.delete(f"/api/events/{event.id}", headers=admin_headers).status_code == 204
    assert client.delete(f"/api/events/{event.id}", headers=admin_headers).status_code == 404


def test_delete_event_with_bookings_returns_409(
    client: TestClient,
    admin_headers: dict[str, str],
    normal_user: User,
    event_factory: Callable[..., Event],
    db_session: Session,
    frozen_clock: FrozenClock,
) -> None:
    event = event_factory()
    booking = Booking(
        user_id=normal_user.id,
        event_id=event.id,
        tickets=2,
        total_price=Decimal("998.00"),
        booked_at=frozen_clock.now(),
        status=BookingStatus.CONFIRMED,
    )
    db_session.add(booking)
    db_session.commit()

    resp = client.delete(f"/api/events/{event.id}", headers=admin_headers)

    assert resp.status_code == 409
    assert resp.json()["code"] == "EVENT_HAS_BOOKINGS"
