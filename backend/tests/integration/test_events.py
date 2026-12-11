from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from fastapi.testclient import TestClient

from app.models import Event
from tests.conftest import FrozenClock


def _valid_event_payload(
    frozen_clock: FrozenClock,
    *,
    event_code: str = "CONF-2026",
    name: str = "PyCon India",
    venue: str = "Bengaluru",
    category: str = "conference",
    days_ahead: int = 10,
    ticket_price: str = "1500.00",
    seats_available: int = 200,
) -> dict[str, object]:
    dt = (frozen_clock.now() + timedelta(days=days_ahead)).isoformat()
    return {
        "event_code": event_code,
        "name": name,
        "venue": venue,
        "category": category,
        "event_datetime": dt,
        "ticket_price": ticket_price,
        "seats_available": seats_available,
    }


def test_create_event_success_admin(
    client: TestClient,
    admin_headers: dict[str, str],
    frozen_clock: FrozenClock,
) -> None:
    payload = _valid_event_payload(frozen_clock)
    resp = client.post("/api/events", json=payload, headers=admin_headers)

    assert resp.status_code == 201
    body = resp.json()
    assert body["event_code"] == "CONF-2026"
    assert body["name"] == "PyCon India"
    assert body["category"] == "conference"
    assert Decimal(body["ticket_price"]) == Decimal("1500.00")
    assert body["seats_available"] == 200


def test_create_event_normalizes_offset_datetime_to_utc(
    client: TestClient,
    admin_headers: dict[str, str],
    frozen_clock: FrozenClock,
) -> None:
    payload = _valid_event_payload(frozen_clock)
    # +05:30 offset should be normalized to UTC
    ist_dt = datetime(2026, 12, 20, 18, 0, 0, tzinfo=UTC) + timedelta(hours=5, minutes=30)
    payload["event_datetime"] = ist_dt.strftime("%Y-%m-%dT%H:%M:%S+05:30")

    resp = client.post("/api/events", json=payload, headers=admin_headers)

    assert resp.status_code == 201
    parsed = datetime.fromisoformat(resp.json()["event_datetime"])
    assert parsed.utcoffset() == timedelta(0)


def test_create_event_requires_admin_and_auth(
    client: TestClient,
    user_headers: dict[str, str],
    frozen_clock: FrozenClock,
) -> None:
    payload = _valid_event_payload(frozen_clock)

    assert client.post("/api/events", json=payload).status_code == 401
    forbidden = client.post("/api/events", json=payload, headers=user_headers)
    assert forbidden.status_code == 403
    assert forbidden.json()["code"] == "FORBIDDEN"


def test_create_event_duplicate_code_returns_409(
    client: TestClient,
    admin_headers: dict[str, str],
    frozen_clock: FrozenClock,
) -> None:
    payload = _valid_event_payload(frozen_clock, event_code="DUP-1")
    assert client.post("/api/events", json=payload, headers=admin_headers).status_code == 201

    dup = client.post("/api/events", json=payload, headers=admin_headers)

    assert dup.status_code == 409
    assert dup.json()["code"] == "EVENT_CODE_EXISTS"


def test_create_event_validation_errors_return_422(
    client: TestClient,
    admin_headers: dict[str, str],
    frozen_clock: FrozenClock,
) -> None:
    bad_category = _valid_event_payload(frozen_clock, event_code="E1", category="festival")
    neg_price = _valid_event_payload(frozen_clock, event_code="E2", ticket_price="-1.00")
    neg_seats = _valid_event_payload(frozen_clock, event_code="E3", seats_available=-5)
    bad_dt = _valid_event_payload(frozen_clock, event_code="E4")
    bad_dt["event_datetime"] = "not-a-date"
    naive_dt = _valid_event_payload(frozen_clock, event_code="E5")
    naive_dt["event_datetime"] = "2026-12-25T18:00:00"
    past_dt = _valid_event_payload(frozen_clock, event_code="E6", days_ahead=-1)
    missing = {"event_code": "E7"}

    for payload in (bad_category, neg_price, neg_seats, bad_dt, naive_dt, past_dt, missing):
        resp = client.post("/api/events", json=payload, headers=admin_headers)
        assert resp.status_code == 422, f"Expected 422 for {payload}, got {resp.status_code}"
        assert resp.json()["code"] == "VALIDATION_ERROR"


def test_list_upcoming_events_filters_past_and_boundary_and_paginates(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    frozen_clock: FrozenClock,
) -> None:
    now = frozen_clock.now()
    # Past and exact-now events must be excluded
    event_factory(event_code="PAST", event_datetime=now - timedelta(seconds=1))
    event_factory(event_code="EXACT-NOW", event_datetime=now)
    # Upcoming events out of order
    event_factory(event_code="UP-3", event_datetime=now + timedelta(days=3))
    event_factory(event_code="UP-1", event_datetime=now + timedelta(days=1))
    event_factory(event_code="UP-2", event_datetime=now + timedelta(days=2))

    page1 = client.get("/api/events?page=1&page_size=2", headers=user_headers)
    assert page1.status_code == 200
    b1 = page1.json()
    assert b1["total"] == 3
    assert b1["page"] == 1
    assert b1["page_size"] == 2
    assert [e["event_code"] for e in b1["items"]] == ["UP-1", "UP-2"]

    page2 = client.get("/api/events?page=2&page_size=2", headers=user_headers)
    assert page2.status_code == 200
    b2 = page2.json()
    assert b2["total"] == 3
    assert [e["event_code"] for e in b2["items"]] == ["UP-3"]


def test_list_events_rejects_invalid_pagination(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    assert client.get("/api/events?page=0", headers=user_headers).status_code == 422
    assert client.get("/api/events?page_size=101", headers=user_headers).status_code == 422
