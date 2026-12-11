# ADR-002: Layering and Injected Clock

## Context
Several core business rules depend on the current time: rejecting past events on creation/booking, filtering upcoming events, and disallowing cancellation at or after event start time. Calling `datetime.now()` directly inside services or SQL queries makes time-boundary tests brittle.

## Options
1. **Call `datetime.now(UTC)` directly and monkeypatch `datetime` in tests.**
2. **Inject a `Clock` dependency (`Clock.now() -> datetime`) into FastAPI routes and services.**

## Decision
Use a layered modular monolith (`api` -> `services` -> `repositories` -> `models`) and inject a `Clock` protocol (`SystemClock` in production, `FrozenClock` in tests) via FastAPI `Depends`.

## Consequences
- Time-boundary tests (booking 1 second before vs. at start time, cancelling at start time) are deterministic without monkeypatching stdlib `datetime`.
- Repositories stay focused on SQLAlchemy queries; services stay focused on business rules and transaction boundaries.
- Slightly more plumbing to pass `now` into service methods, which keeps dependencies explicit.
