from collections.abc import Callable
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Event, User
from tests.conftest import FrozenClock


def test_book_tickets_success_and_price_snapshot(
    client: TestClient,
    user_headers: dict[str, str],
    admin_headers: dict[str, str],
    normal_user: User,
    event_factory: Callable[..., Event],
    db_session: Session,
    frozen_clock: FrozenClock,
) -> None:
    event = event_factory(ticket_price=Decimal("250.50"), seats_available=10)

    resp = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 3},
        headers=user_headers,
    )

    assert resp.status_code == 201
    body = resp.json()
    assert body["user_id"] == normal_user.id
    assert body["event_id"] == event.id
    assert body["tickets"] == 3
    assert Decimal(body["total_price"]) == Decimal("751.50")
    assert body["status"] == "confirmed"
    assert datetime.fromisoformat(body["booked_at"]) == frozen_clock.now()

    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None
    assert refreshed.seats_available == 7

    # Price change afterwards does not affect existing booking
    upd = client.put(
        f"/api/events/{event.id}",
        json={"ticket_price": "999.00"},
        headers=admin_headers,
    )
    assert upd.status_code == 200
    mine = client.get("/api/bookings/me", headers=user_headers)
    assert mine.status_code == 200
    assert Decimal(mine.json()[0]["total_price"]) == Decimal("751.50")


def test_book_tickets_strict_integer_validation_leaves_seats_unchanged(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    db_session: Session,
) -> None:
    event = event_factory(seats_available=10)

    for bad in (0, -2, 1.5, "2", True, None):
        resp = client.post(
            f"/api/events/{event.id}/book",
            json={"tickets": bad},
            headers=user_headers,
        )
        assert resp.status_code == 422, f"Expected 422 for tickets={bad!r}, got {resp.status_code}"
        db_session.expire_all()
        refreshed = db_session.get(Event, event.id)
        assert refreshed is not None and refreshed.seats_available == 10

    missing = client.post(f"/api/events/{event.id}/book", json={}, headers=user_headers)
    assert missing.status_code == 422
    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None and refreshed.seats_available == 10


def test_book_tickets_capacity_boundaries_and_sold_out(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    db_session: Session,
) -> None:
    event = event_factory(seats_available=3)

    too_many = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 4}, headers=user_headers
    )
    assert too_many.status_code == 409
    assert too_many.json()["code"] == "INSUFFICIENT_SEATS"
    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None and refreshed.seats_available == 3

    exact = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 3}, headers=user_headers
    )
    assert exact.status_code == 201
    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None and refreshed.seats_available == 0

    sold_out = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 1}, headers=user_headers
    )
    assert sold_out.status_code == 409
    assert sold_out.json()["code"] == "INSUFFICIENT_SEATS"


def test_book_tickets_past_exact_now_unknown_and_unauthenticated(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    frozen_clock: FrozenClock,
) -> None:
    past = event_factory(event_datetime=frozen_clock.now() - timedelta(minutes=1))
    exact_now = event_factory(event_datetime=frozen_clock.now())

    assert client.post(f"/api/events/{past.id}/book", json={"tickets": 1}).status_code == 401
    assert (
        client.post(
            "/api/events/99999/book", json={"tickets": 1}, headers=user_headers
        ).status_code
        == 404
    )

    past_resp = client.post(
        f"/api/events/{past.id}/book", json={"tickets": 1}, headers=user_headers
    )
    assert past_resp.status_code == 409
    assert past_resp.json()["code"] == "EVENT_ALREADY_STARTED"

    now_resp = client.post(
        f"/api/events/{exact_now.id}/book", json={"tickets": 1}, headers=user_headers
    )
    assert now_resp.status_code == 409
    assert now_resp.json()["code"] == "EVENT_ALREADY_STARTED"


def test_my_bookings_isolation_newest_first_and_cancellable_clock(
    client: TestClient,
    user_headers: dict[str, str],
    admin_headers: dict[str, str],
    event_factory: Callable[..., Event],
    frozen_clock: FrozenClock,
) -> None:
    soon = event_factory(
        event_code="SOON", event_datetime=frozen_clock.now() + timedelta(minutes=30)
    )
    later = event_factory(
        event_code="LATER", event_datetime=frozen_clock.now() + timedelta(days=5)
    )

    b1 = client.post(f"/api/events/{soon.id}/book", json={"tickets": 1}, headers=user_headers)
    assert b1.status_code == 201
    frozen_clock.advance(minutes=5)
    b2 = client.post(f"/api/events/{later.id}/book", json={"tickets": 2}, headers=user_headers)
    assert b2.status_code == 201
    # Admin's booking must not appear in normal user's /bookings/me
    assert client.post(
        f"/api/events/{later.id}/book", json={"tickets": 1}, headers=admin_headers
    ).status_code == 201

    mine = client.get("/api/bookings/me", headers=user_headers)
    assert mine.status_code == 200
    items = mine.json()
    assert [b["id"] for b in items] == [b2.json()["id"], b1.json()["id"]]
    assert all(b["cancellable"] is True for b in items)
    assert items[0]["event"]["event_code"] == "LATER"

    # Advance clock to exact start time of `soon`: `soon` becomes non-cancellable
    frozen_clock.set(soon.event_datetime)
    after = client.get("/api/bookings/me", headers=user_headers).json()
    by_id = {b["id"]: b for b in after}
    assert by_id[b1.json()["id"]]["cancellable"] is False
    assert by_id[b2.json()["id"]]["cancellable"] is True


def test_cancel_booking_returns_seats_and_rejects_double_cancel(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    db_session: Session,
) -> None:
    event = event_factory(seats_available=10)
    booked = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 3}, headers=user_headers
    ).json()

    cancelled = client.post(f"/api/bookings/{booked['id']}/cancel", headers=user_headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None and refreshed.seats_available == 10

    twice = client.post(f"/api/bookings/{booked['id']}/cancel", headers=user_headers)
    assert twice.status_code == 409
    assert twice.json()["code"] == "BOOKING_ALREADY_CANCELLED"
    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None and refreshed.seats_available == 10


def test_cancel_booking_owner_only_403_and_404(
    client: TestClient,
    user_headers: dict[str, str],
    admin_headers: dict[str, str],
    event_factory: Callable[..., Event],
) -> None:
    event = event_factory(seats_available=10)
    booked = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 2}, headers=user_headers
    ).json()

    assert client.post("/api/bookings/99999/cancel", headers=user_headers).status_code == 404
    forbidden = client.post(f"/api/bookings/{booked['id']}/cancel", headers=admin_headers)
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == "FORBIDDEN"


def test_cancel_booking_at_or_after_start_time_rejected(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    frozen_clock: FrozenClock,
) -> None:
    event = event_factory(
        event_datetime=frozen_clock.now() + timedelta(minutes=30), seats_available=10
    )
    booked = client.post(
        f"/api/events/{event.id}/book", json={"tickets": 2}, headers=user_headers
    ).json()

    frozen_clock.set(event.event_datetime)
    resp = client.post(f"/api/bookings/{booked['id']}/cancel", headers=user_headers)
    assert resp.status_code == 409
    assert resp.json()["code"] == "EVENT_ALREADY_STARTED"
