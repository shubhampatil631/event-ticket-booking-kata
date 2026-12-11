from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Event


def test_idempotency_key_returns_original_booking_and_decrements_once(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    db_session: Session,
) -> None:
    event = event_factory(seats_available=10)
    headers = {**user_headers, "Idempotency-Key": "order-abc-1"}

    first = client.post(f"/api/events/{event.id}/book", json={"tickets": 2}, headers=headers)
    second = client.post(f"/api/events/{event.id}/book", json={"tickets": 2}, headers=headers)

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]

    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None and refreshed.seats_available == 8


def test_idempotency_key_scoped_per_user(
    client: TestClient,
    user_headers: dict[str, str],
    admin_headers: dict[str, str],
    event_factory: Callable[..., Event],
    db_session: Session,
) -> None:
    event = event_factory(seats_available=10)

    r1 = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers={**user_headers, "Idempotency-Key": "shared-key"},
    )
    r2 = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 3},
        headers={**admin_headers, "Idempotency-Key": "shared-key"},
    )

    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["id"] != r2.json()["id"]

    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None and refreshed.seats_available == 5


def test_idempotency_key_with_different_payload_returns_409(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    db_session: Session,
) -> None:
    e1 = event_factory(seats_available=10)
    e2 = event_factory(seats_available=10)
    headers = {**user_headers, "Idempotency-Key": "reuse-key"}

    first = client.post(f"/api/events/{e1.id}/book", json={"tickets": 2}, headers=headers)
    assert first.status_code == 201

    diff_tickets = client.post(f"/api/events/{e1.id}/book", json={"tickets": 3}, headers=headers)
    assert diff_tickets.status_code == 409
    assert diff_tickets.json()["code"] == "IDEMPOTENCY_KEY_CONFLICT"

    diff_event = client.post(f"/api/events/{e2.id}/book", json={"tickets": 2}, headers=headers)
    assert diff_event.status_code == 409
    assert diff_event.json()["code"] == "IDEMPOTENCY_KEY_CONFLICT"

    db_session.expire_all()
    refreshed1 = db_session.get(Event, e1.id)
    refreshed2 = db_session.get(Event, e2.id)
    assert refreshed1 is not None and refreshed1.seats_available == 8
    assert refreshed2 is not None and refreshed2.seats_available == 10


def test_idempotency_key_concurrent_retries_decrement_once(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    db_session: Session,
) -> None:
    event = event_factory(seats_available=10)
    headers = {**user_headers, "Idempotency-Key": "race-key"}

    def attempt(_i: int) -> tuple[int, int]:
        resp = client.post(f"/api/events/{event.id}/book", json={"tickets": 2}, headers=headers)
        return int(resp.status_code), int(resp.json()["id"])

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(attempt, range(10)))

    assert all(status_code == 201 for status_code, _ in results)
    booking_ids = {bid for _, bid in results}
    assert len(booking_ids) == 1

    db_session.expire_all()
    refreshed = db_session.get(Event, event.id)
    assert refreshed is not None and refreshed.seats_available == 8
