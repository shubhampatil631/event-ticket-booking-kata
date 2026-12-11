# ADR-004: Search Filtering and Offset Pagination

## Context
The API needs `GET /api/events` (upcoming events sorted by date ascending) and `GET /api/events/search` (filtering by name, venue, category, date range, and price range), both paginated.

## Options
1. **Offset pagination (`page`, `page_size`, `total`)** using SQL `LIMIT`/`OFFSET` plus `COUNT(*)`.
2. **Keyset (cursor) pagination** using `(event_datetime, id)` as an opaque cursor.

## Decision
Use **offset pagination** (`page >= 1`, `1 <= page_size <= 100`, default `20`) returning `{items, page, page_size, total}`.

## Consequences
- Fits a standard page-numbered UI and gives callers `total` for page counts.
- Simple to test and combine with dynamic SQLAlchemy filter predicates.
- Trade-off: `OFFSET` degrades on very deep pages and can shift items if rows are inserted between page fetches. At event-catalog scale (hundreds to low thousands of upcoming events) this is negligible; if catalog size grows 100x, we can switch to keyset pagination without changing the domain rules.
- For search performance, we add a migration (`0002`) indexing `ticket_price` and `(event_datetime, ticket_price)` alongside the existing indexes on `event_code`, `category`, and `event_datetime`.
