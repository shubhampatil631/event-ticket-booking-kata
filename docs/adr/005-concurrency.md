# ADR-005: Concurrency Control for Ticket Booking and Cancellation

## Context
The naive read-check-write flow allowed 35 of 50 parallel `tickets=1` requests to succeed for a 10-seat event (reproduced in `test_concurrent_bookings_do_not_oversell`). Multiple transactions read `seats_available = 10` before any committed, causing lost updates and overselling.

## Options
1. **Atomic conditional `UPDATE` in PostgreSQL (chosen):**
   `UPDATE events SET seats_available = seats_available - :n WHERE id = :id AND seats_available >= :n RETURNING ticket_price`, followed by `INSERT INTO bookings` in the same transaction. For cancellation: `UPDATE bookings SET status = 'cancelled' WHERE id = :id AND status = 'confirmed' RETURNING tickets` followed by `UPDATE events SET seats_available = seats_available + :tickets WHERE id = :event_id` in the same transaction.
2. **`SELECT ... FOR UPDATE` pessimistic row lock:** Locks the event row on read before checking `seats_available` in Python. Works well, though holds the row lock slightly longer across Python round-trips.
3. **Optimistic locking (`version` column) with application retry:** Adds retry loops on version conflicts; under hot-event contention (50 concurrent buyers), most threads fail and retry repeatedly.
4. **`SERIALIZABLE` isolation with retry:** Causes serialization failures (`40001`) that require retry boilerplate on every caller.
5. **Queue / serialized worker:** Smooths extreme spikes, but turns `POST /book` asynchronous and adds infrastructure complexity not justified here.

## Decision
Use **atomic conditional `UPDATE` inside a single PostgreSQL transaction**, backed by `CHECK (seats_available >= 0)` as a database safety net.

## Consequences
- Zero overselling and zero double-refunds on concurrent cancellations without application retry loops.
- PostgreSQL acquires a row-level lock only for the `UPDATE` statement duration within the transaction.
- If a booking fails the `Idempotency-Key` insert later in the same transaction, rolling back the transaction automatically restores `seats_available`.
- Idempotency key conflicts (`(user_id, key)` reused with a different payload) return `409 Conflict` (`IDEMPOTENCY_KEY_CONFLICT`) rather than `422`, because the request body itself is valid and the conflict is against existing server state.
