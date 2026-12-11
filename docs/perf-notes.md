# Search Performance Notes (50,000 Events)

Measured on PostgreSQL 16 (`db-test`) using `backend/scripts/benchmark_search.py` with 50,000 generated `events` rows, filtering a 5-day date window and a `500.00–900.00` price range (`LIMIT 20`, ordered by `event_datetime ASC, id ASC`).

## Summary
- **Before indexes:** `Seq Scan` + top-N heapsort — **18.673 ms** execution time (`723` shared buffer hits, `49,395` rows filtered out).
- **After indexes (`ix_events_datetime_price`):** `Index Scan` + `Incremental Sort` — **0.575 ms** execution time (`24` buffers touched: `21` hit, `3` read).

## Before Indexes (`EXPLAIN (ANALYZE, BUFFERS)`)
```text
Limit  (cost=1854.65..1854.70 rows=20 width=61) (actual time=16.912..16.919 rows=20 loops=1)
  Buffers: shared hit=723
  ->  Sort  (cost=1854.65..1855.28 rows=250 width=61) (actual time=16.816..16.820 rows=20 loops=1)
        Sort Key: event_datetime, id
        Sort Method: top-N heapsort  Memory: 27kB
        Buffers: shared hit=723
        ->  Seq Scan on events  (cost=0.00..1848.00 rows=250 width=61) (actual time=0.138..15.950 rows=605 loops=1)
              Filter: ((event_datetime > '2026-12-15 12:00:00+00'::timestamp with time zone) AND (event_datetime >= '2026-12-25 12:00:00+00'::timestamp with time zone) AND (event_datetime <= '2026-12-30 12:00:00+00'::timestamp with time zone) AND (ticket_price >= 500.00) AND (ticket_price <= 900.00))
              Rows Removed by Filter: 49395
              Buffers: shared hit=723
Planning Time: 4.702 ms
Execution Time: 18.673 ms
```

## After Indexes (`EXPLAIN (ANALYZE, BUFFERS)`)
```text
Limit  (cost=4.51..82.25 rows=20 width=61) (actual time=0.343..0.350 rows=20 loops=1)
  Buffers: shared hit=21 read=3
  ->  Incremental Sort  (cost=4.51..937.46 rows=240 width=61) (actual time=0.339..0.342 rows=20 loops=1)
        Sort Key: event_datetime, id
        Presorted Key: event_datetime
        Full-sort Groups: 1  Sort Method: quicksort  Average Memory: 27kB  Peak Memory: 27kB
        Buffers: shared hit=21 read=3
        ->  Index Scan using ix_events_datetime_price on events  (cost=0.41..927.12 rows=240 width=61) (actual time=0.219..0.244 rows=21 loops=1)
              Index Cond: ((event_datetime > '2026-12-15 12:00:00+00'::timestamp with time zone) AND (event_datetime >= '2026-12-25 12:00:00+00'::timestamp with time zone) AND (event_datetime <= '2026-12-30 12:00:00+00'::timestamp with time zone) AND (ticket_price >= 500.00) AND (ticket_price <= 900.00))
              Buffers: shared hit=21 read=3
Planning Time: 1.998 ms
Execution Time: 0.575 ms
```
