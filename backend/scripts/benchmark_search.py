from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import text

from app.core.config import Settings
from app.db.session import create_db_engine

SEARCH_SQL = """
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, event_code, name, venue, category, event_datetime, ticket_price, seats_available
FROM events
WHERE event_datetime > :now
  AND event_datetime >= :date_from
  AND event_datetime <= :date_to
  AND ticket_price >= :min_price
  AND ticket_price <= :max_price
ORDER BY event_datetime ASC, id ASC
LIMIT 20
"""


def main() -> None:
    settings = Settings()
    engine = create_db_engine(settings.test_database_url, statement_timeout_ms=60000)
    now = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)
    categories = ["concert", "conference", "sports", "theatre"]

    with engine.begin() as conn:
        conn.execute(text("DELETE FROM events WHERE event_code LIKE 'BENCH-%'"))
        rows = [
            {
                "event_code": f"BENCH-{i:06d}",
                "name": f"Event {i}",
                "venue": f"Venue {i % 50}",
                "category": categories[i % 4],
                "event_datetime": now + timedelta(hours=(i % 2000) - 200),
                "ticket_price": Decimal(str(100 + (i % 5000))),
                "seats_available": 100,
                "created_at": now,
                "updated_at": now,
            }
            for i in range(50_000)
        ]
        conn.execute(
            text(
                "INSERT INTO events (event_code, name, venue, category, event_datetime, "
                "ticket_price, seats_available, created_at, updated_at) "
                "VALUES (:event_code, :name, :venue, :category, :event_datetime, "
                ":ticket_price, :seats_available, :created_at, :updated_at)"
            ),
            rows,
        )

    params = {
        "now": now,
        "date_from": now + timedelta(days=10),
        "date_to": now + timedelta(days=15),
        "min_price": Decimal("500.00"),
        "max_price": Decimal("900.00"),
    }

    with engine.begin() as conn:
        conn.execute(text("DROP INDEX IF EXISTS ix_events_datetime_price"))
        conn.execute(text("DROP INDEX IF EXISTS ix_events_ticket_price"))
        conn.execute(text("DROP INDEX IF EXISTS ix_events_event_datetime"))
        conn.execute(text("ANALYZE events"))
        before = [r[0] for r in conn.execute(text(SEARCH_SQL), params).all()]

        conn.execute(text("CREATE INDEX ix_events_event_datetime ON events (event_datetime)"))
        conn.execute(text("CREATE INDEX ix_events_ticket_price ON events (ticket_price)"))
        conn.execute(
            text("CREATE INDEX ix_events_datetime_price ON events (event_datetime, ticket_price)")
        )
        conn.execute(text("ANALYZE events"))
        after = [r[0] for r in conn.execute(text(SEARCH_SQL), params).all()]

        conn.execute(text("DELETE FROM events WHERE event_code LIKE 'BENCH-%'"))

    print("=== BEFORE INDEXES ===")
    print("\n".join(before))
    print("\n=== AFTER INDEXES ===")
    print("\n".join(after))
    engine.dispose()


if __name__ == "__main__":
    main()
