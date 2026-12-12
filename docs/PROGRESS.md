# Project Progress & Evaluation Record

Per-part log of changes, decisions, commits, and verified checks.

---

## Part 0 — Context, Rules, and Repo Initialization
- **Commits:** `ea697e3`, `a2b0db3`
- **Changes:** Initialized repo with [README.md](file:///d:/agents/event-ticket-booking-kata/README.md), [.gitignore](file:///d:/agents/event-ticket-booking-kata/.gitignore), [CLAUDE.md](file:///d:/agents/event-ticket-booking-kata/CLAUDE.md), and `docs/`.

---

## Part 1 — Specification, ADRs, Backend Scaffold, and `/health`
- **Commits:** `0fe9b1e`..`ee2e156`
- **Changes:**
  - Wrote [docs/SPEC.md](file:///d:/agents/event-ticket-booking-kata/docs/SPEC.md), [docs/adr/001-stack.md](file:///d:/agents/event-ticket-booking-kata/docs/adr/001-stack.md), and [docs/adr/002-layering-and-clock.md](file:///d:/agents/event-ticket-booking-kata/docs/adr/002-layering-and-clock.md).
  - Scaffolded `backend/` with FastAPI app factory, settings, injected `Clock`, SQLAlchemy 2 models (`User`, `Event`, `Booking` with DB `CHECK` and `UNIQUE` constraints), and Alembic initial migration (`0001`).
  - Added `docker-compose.yml`, `backend/Dockerfile`, `.env.example`, `Makefile`, `ruff` + `mypy` config, and `.github/workflows/ci.yml`.
  - Added Postgres test harness (`backend/tests/integration/conftest.py`) and TDD walking skeleton for `GET /health`.
- **Checks run:** `uv run ruff check .` passed; `uv run mypy app tests` passed (23 files). Integration test `test_health_returns_ok` errored at DB connection because Docker Desktop daemon was not running locally.

---

## Part 2 — Authentication, Roles, and Central Error Handling
- **Commits:** `bae654e`..`832c12a`
- **Changes:**
  - Standardized error JSON (`code`, `message`, `details`, `request_id`) and `X-Request-ID` middleware in `backend/app/core/errors.py`.
  - Implemented bcrypt `PasswordHasher` (configurable rounds) and clock-aware JWT encode/decode in `backend/app/core/security.py`.
  - Added `UserRepository`, `AuthService` (with dummy bcrypt check on unknown email), `require_user`/`require_admin` guards, `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`, and `python -m app.seed_admin`.
  - Added [docs/adr/003-auth-jwt.md](file:///d:/agents/event-ticket-booking-kata/docs/adr/003-auth-jwt.md) and updated traceability in [docs/SPEC.md](file:///d:/agents/event-ticket-booking-kata/docs/SPEC.md).
- **Checks run:** `uv run pytest tests/unit/ --cov=app --cov-report=term-missing` passed (12/12 unit tests; `errors.py` 95%, `security.py` 98%, `auth_service.py` 93%); `uv run ruff check .` passed; `uv run mypy app tests` passed (36 files). Integration tests in `tests/integration/test_auth.py` await Docker Desktop (`db-test`) to run against PostgreSQL.

---

## Part 3 — Events CRUD, Search, and Pagination
- **Commits:** `286f2a7`..HEAD (Part 3)
- **Changes:**
  - Added [adr/004-search-and-pagination.md](adr/004-search-and-pagination.md) and updated `SPEC.md` pagination/update semantics and traceability matrix.
  - Added `EventCategory` (`concert`, `conference`, `sports`, `theatre`), UTC normalization validator, `EventRepository`, `EventService`, and `/api/events` endpoints (`POST`, `GET`, `GET /search`, `PUT /:id`, `DELETE /:id`).
  - Added Alembic migration `0002_event_search_indexes.py` (`ix_events_ticket_price`, `ix_events_datetime_price`).
  - Added integration tests (`test_events.py`, `test_events_search.py`, `test_events_manage.py`) and `EventService` unit tests (`test_event_service.py`).
- **Checks run:** `uv run pytest --cov=app --cov-report=term-missing` against live PostgreSQL 16 (`db-test`) **passed (40/40 tests, 93% total coverage)**; `uv run ruff check .` passed; `uv run mypy app tests` passed (44 files). Fixed a real `Decimal` JSON serialization bug in `app/core/errors.py` caught by `test_create_event_validation_errors_return_422` when running against Postgres.

---

## Part 4 — Bookings, Cancellation, and Add-Seats
- **Commits:** `16d3326`..HEAD (Part 4)
- **Changes:**
  - Added `StrictInt` validation for `seats` (`>= 1`) and `tickets` (`>= 1`), rejecting `0`, negatives, floats, numeric strings, booleans, and `null`.
  - Implemented `POST /api/events/:id/add-seats` (admin only), `POST /api/events/:id/book` (price snapshot at booking time, `booked_at` from `Clock`, past/exact-start/sold-out guards), `GET /api/bookings/me` (user-isolated, newest-first, server-computed `cancellable`), and `POST /api/bookings/:id/cancel` (owner-only 403/404, double-cancel 409, pre-start guard, seat return).
  - Kept booking read-check-write naive as planned; row-level locking (`SELECT ... FOR UPDATE`) is deferred to Part 5.
  - Updated `docs/SPEC.md` traceability matrix and `CLAUDE.md` checklist.
- **Checks run:** `uv run pytest --cov=app --cov-report=term-missing` against PostgreSQL 16 (`db-test`) **passed (50/50 tests, 94% total coverage)**; booking/cancel coverage: `api/bookings.py` 100%, `repositories/booking_repository.py` 100%, `schemas/booking.py` 100%, `services/booking_service.py` 98%; `uv run ruff check .` passed; `uv run mypy app tests` passed (50 files).

---

## Part 5 — Concurrency, Idempotency, Rate Limiting, and Operability
- **Commits:** `d1f6e80`..HEAD (Part 5)
- **Changes:**
  - Reproduced naive lost-update race (`35/50` bookings succeeded for `10` seats) in `test_concurrent_bookings_do_not_oversell`.
  - Fixed booking and cancellation with atomic conditional SQL `UPDATE`s in one transaction, added cancel-vs-cancel and cancel-vs-book concurrency tests, and documented alternatives in [adr/005-concurrency.md](adr/005-concurrency.md).
  - Added `Idempotency-Key` support (`idempotency_keys` table in migration `0003`, `UNIQUE(user_id, key)`, `409` on payload mismatch, concurrent retry resolution).
  - Added `InMemoryFixedWindowLimiter` behind `RateLimiterProtocol` on login, register, and book (`429` + `Retry-After`).
  - Split `/health` (liveness) and `/ready` (DB check), added structured JSON request logging with `X-Request-ID`, and configured SQLAlchemy pool (`10/20`) and `statement_timeout=5000ms`.
  - Benchmarked 50,000 events in `backend/scripts/benchmark_search.py` and recorded `EXPLAIN ANALYZE` in [perf-notes.md](perf-notes.md) (`18.673 ms` -> `0.575 ms`).
- **Checks run:** `test_concurrency.py` passed **20/20** consecutive runs; full suite `uv run pytest --cov=app --cov-report=term-missing` **passed (60/60 tests, 95% total coverage)**; `uv run ruff check .` passed; `uv run mypy app tests` passed (57 files).

---

## Part 6 — Frontend Part A (Auth, Events Dashboard, Search, Booking Modal)
- **Commits:** `5e17a22`..HEAD (Part 6)
- **Changes:**
  - Documented palette, typography, and layout in [design-notes.md](design-notes.md) and `localStorage` XSS trade-offs in [adr/006-spa-token-storage.md](adr/006-spa-token-storage.md).
  - Scaffolded `frontend/` (React 18 + Vite + TypeScript + Tailwind + React Router + Vitest/RTL).
  - Added typed `apiFetch` client (`Authorization: Bearer`, `{code, message, details, request_id}` error parsing, `401` auto-logout), `AuthContext`, `ToastContext`, `ProtectedRoute`, and shared UI primitives (`Button`, `Input`, `Modal`, `Badge`, `Skeleton`, `EmptyState`).
  - Implemented `LoginPage`, `RegisterPage`, `EventsPage` (pagination, skeletons, empty/error states), `SearchBar` (debounced, URL-synced, reset), `EventCard` (local date, low-stock hint, sold-out/started disabled states), and `BookModal` (quantity stepper, live total, `Idempotency-Key` per attempt).
- **Checks run:** `npm test` **passed (8/8 tests across 3 files)**; `npm run typecheck` passed; `npm run lint` passed; `npm run build` passed. Live `docker-compose` run awaits Docker Desktop daemon startup.

---

## Part 7 — Frontend Part B (My Bookings, Admin Console, Polish, Playwright E2E)
- **Commits:** `cfcaaf1`..HEAD (Part 7)
- **Changes:**
  - Implemented `MyBookingsPage` (server-driven `cancellable` flag, confirm cancel dialog, muted cancelled cards, empty state with link to `/`).
  - Implemented `AdminPage`, `EventFormModal` (validation + duplicate-code `409` display), `AddSeatsModal`, and delete confirmation explaining booking-history protection.
  - Added `NotFoundPage` (404), session-expired toast on `401`, and responsive layout/table.
  - Added component tests in `MyBookingsAndAdmin.test.tsx` and Playwright E2E smoke + screenshot capture suite in `frontend/e2e/smoke.spec.ts`.
- **Checks run:** `npm test` **passed (11/11 tests across 4 files)**; `npm run typecheck` passed; `npm run lint` passed; `npm run build` passed. Playwright live E2E + screenshot capture into `docs/screenshots/` awaits Docker Desktop (`docker-compose` stack) running.

---

## Part 8 — Documentation
- **Commits:** `d06ac40`..HEAD (Part 8)
- **Changes:**
  - Aligned `docs/adr/001-stack.md` with atomic conditional `UPDATE`s and added `docs/adr/007-rate-limiting-and-error-format.md`.
  - Wrote `docs/SCALING.md` covering 10x/100x scaling triggers, trade-offs, and Mermaid diagrams.
  - Wrote full `README.md` with architecture, ADRs, problems encountered, API reference, git history guide, real test report, scaling summary, and honest "My AI Usage" section (with `[ADD MY OWN WORDS HERE]` placeholder).
- **Checks run:** Backend `pytest tests/unit/` (**15 passed**), `ruff check .` (clean), `mypy app tests scripts` (clean, 58 files); Frontend `npm test` (**11 passed**), `npm run typecheck` (clean), `npm run lint` (clean). Postgres integration & Playwright E2E not re-run in Part 8 (Docker Desktop stopped).

---

## Part 9 — Final Audit & Submission Prep
- **Changes:**
  - Fixed ESM `__dirname` and strict button locator in `frontend/e2e/smoke.spec.ts` and executed `npm run test:e2e` against live FastAPI + PostgreSQL 16 + Vite (**2 passed in 10.7s**).
  - Captured 7 real screenshots in `docs/screenshots/` (`01-login.png` .. `07-mobile-375px.png`) and updated `README.md` with hero/gallery screenshots and verified test numbers.
  - Added `prompts/README.md` and created `../INTERVIEW_PREP.md` outside the repo.
- **Checks run:** `pytest` **60/60** (95% coverage), `ruff` clean, `mypy` clean (58 files), `npm test` **11/11**, `tsc` & `eslint` clean, `npm run test:e2e` **2/2**. Clean-room clone check executed on `D:\agents\clean-room-test`.
