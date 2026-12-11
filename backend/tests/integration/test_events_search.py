from collections.abc import Callable
from datetime import timedelta
from decimal import Decimal

from fastapi.testclient import TestClient

from app.models import Event
from tests.conftest import FrozenClock


def test_search_events_filters_individually_and_combined(
    client: TestClient,
    user_headers: dict[str, str],
    event_factory: Callable[..., Event],
    frozen_clock: FrozenClock,
) -> None:
    now = frozen_clock.now()
    # Past event should never appear in search results
    event_factory(
        event_code="PAST-ROCK",
        name="Rock Night",
        venue="Mumbai Arena",
        category="concert",
        event_datetime=now - timedelta(days=1),
        ticket_price=Decimal("500.00"),
    )
    event_factory(
        event_code="UP-ROCK",
        name="Indie Rock Fest",
        venue="Mumbai Arena",
        category="concert",
        event_datetime=now + timedelta(days=5),
        ticket_price=Decimal("750.00"),
    )
    event_factory(
        event_code="UP-CONF",
        name="PyCon India",
        venue="Bengaluru Center",
        category="conference",
        event_datetime=now + timedelta(days=15),
        ticket_price=Decimal("2000.00"),
    )

    # name partial + case-insensitive
    by_name = client.get("/api/events/search?name=rock", headers=user_headers)
    assert by_name.status_code == 200
    assert [e["event_code"] for e in by_name.json()["items"]] == ["UP-ROCK"]

    # venue partial + case-insensitive
    by_venue = client.get("/api/events/search?venue=bengaluru", headers=user_headers)
    assert [e["event_code"] for e in by_venue.json()["items"]] == ["UP-CONF"]

    # category
    by_cat = client.get("/api/events/search?category=CONCERT", headers=user_headers)
    assert [e["event_code"] for e in by_cat.json()["items"]] == ["UP-ROCK"]

    # date_from / date_to
    d_from = (now + timedelta(days=10)).isoformat()
    d_to = (now + timedelta(days=20)).isoformat()
    by_date = client.get(
        "/api/events/search",
        params={"date_from": d_from, "date_to": d_to},
        headers=user_headers,
    )
    assert [e["event_code"] for e in by_date.json()["items"]] == ["UP-CONF"]

    # min_price / max_price
    by_price = client.get(
        "/api/events/search?min_price=700&max_price=800",
        headers=user_headers,
    )
    assert [e["event_code"] for e in by_price.json()["items"]] == ["UP-ROCK"]

    # combined filters
    combined = client.get(
        "/api/events/search?name=fest&venue=mumbai&category=concert&min_price=500&max_price=1000",
        headers=user_headers,
    )
    assert [e["event_code"] for e in combined.json()["items"]] == ["UP-ROCK"]


def test_search_events_empty_results_return_200(
    client: TestClient,
    user_headers: dict[str, str],
) -> None:
    resp = client.get("/api/events/search?name=nonexistent", headers=user_headers)
    assert resp.status_code == 200
    assert resp.json() == {"items": [], "page": 1, "page_size": 20, "total": 0}


def test_search_events_invalid_ranges_return_422(
    client: TestClient,
    user_headers: dict[str, str],
    frozen_clock: FrozenClock,
) -> None:
    now = frozen_clock.now()
    bad_dates = client.get(
        "/api/events/search",
        params={
            "date_from": (now + timedelta(days=10)).isoformat(),
            "date_to": (now + timedelta(days=5)).isoformat(),
        },
        headers=user_headers,
    )
    assert bad_dates.status_code == 422

    bad_prices = client.get(
        "/api/events/search?min_price=500&max_price=100",
        headers=user_headers,
    )
    assert bad_prices.status_code == 422
