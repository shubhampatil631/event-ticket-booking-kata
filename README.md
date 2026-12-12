# Stagepass — Event Ticket Booking System

A full-stack Event Ticket Booking System built for the Incubyte Software Craftsperson assessment using strict Test-Driven Development, FastAPI, PostgreSQL 16, and React + TypeScript. It enforces atomic seat inventory under concurrent load, idempotent booking retries, and role-based event management.

> **Live Demo:** [https://event-ticket-booking-kata-frontend-brown.vercel.app/](https://event-ticket-booking-kata-frontend-brown.vercel.app/) | **API Docs:** [https://event-ticket-booking-api-ovzj.onrender.com/docs](https://event-ticket-booking-api-ovzj.onrender.com/docs)

![Stagepass Upcoming Events Dashboard](docs/screenshots/02-events-list.png)

---

## Run It in a Minute

```bash
cp .env.example .env
docker compose up -d --build
```

Run migrations and seed a local admin user (local development only):

```bash
cd backend
uv run alembic upgrade head
ADMIN_NAME="Admin" ADMIN_EMAIL="admin@example.com" ADMIN_PASSWORD="admin12345" uv run python -m app.seed_admin
```

Start the frontend (`http://localhost:5173`):

```bash
cd frontend
npm install && npm run dev
```

API interactive docs are at `http://localhost:8000/docs`.

---

## What It Does

- [x] **User Auth (`POST /api/auth/register`, `POST /api/auth/login`):** Bcrypt password hashing, case-insensitive email, JWT Bearer tokens, `user`/`admin` RBAC (`require_user`, `require_admin`).
- [x] **Event Management (`POST`, `GET`, `GET /search`, `PUT`, `DELETE`):** Admin-only CRUD, unique `event_code` (`409`), category enum (`concert`, `conference`, `sports`, `theatre`), UTC normalization, upcoming-only listing with offset pagination.
- [x] **Search & Filtering:** Name, venue, category, date range, and price range combined with logical `AND`, backed by PostgreSQL indexes.
- [x] **Ticket Booking (`POST /api/events/:id/book`):** `StrictInt >= 1` validation, price snapshotting at booking time, past/sold-out guards, atomic conditional `UPDATE` preventing overselling, and `Idempotency-Key` support.
- [x] **Add Seats (`POST /api/events/:id/add-seats`):** Admin-only positive integer seat increment.
- [x] **My Bookings & Cancellation (`GET /api/bookings/me`, `POST /api/bookings/:id/cancel`):** User-isolated newest-first list with server-computed `cancellable` flag; owner-only pre-start cancellation returning seats atomically once.
- [x] **Frontend SPA:** React + Vite + TypeScript + Tailwind UI with login/register validation, URL-synced debounced search, booking quantity modal, My Bookings cancel flow, and Admin Console.

---

## Architecture

```mermaid
flowchart LR
  SPA["React + Vite SPA\n(localStorage JWT)"] -->|Authorization: Bearer + Idempotency-Key| API["FastAPI\napi -> services -> repositories"]
  API -->|SQLAlchemy 2 + Atomic UPDATEs| DB[(PostgreSQL 16)]
```

I structured the backend as a layered modular monolith:
1. **`api/`** parses requests, enforces auth/rate-limit dependencies, and maps responses.
2. **`services/`** enforces business rules, transaction boundaries, and time checks via an injected `Clock`.
3. **`repositories/`** isolates SQLAlchemy 2 queries and atomic `UPDATE ... WHERE ... RETURNING` statements.
4. **`models/`** enforces database-level invariants (`UNIQUE` on `email` and `event_code`, `UNIQUE(user_id, key)` on `idempotency_keys`, `CHECK` on `seats_available >= 0`, `ticket_price >= 0`, and `tickets >= 1`).

**Booking request flow:** `limit_book` -> `require_user` -> `BookingService.book_tickets` checks `Idempotency-Key` -> verifies event exists and `event_datetime > clock.now()` -> executes `UPDATE events SET seats_available = seats_available - :n WHERE id = :id AND seats_available >= :n RETURNING ticket_price` -> inserts `Booking` + `IdempotencyRecord` -> `COMMIT` (or `ROLLBACK` on `409`).

---

## Decisions I Made

| ADR | Decision | Main Trade-off |
| --- | --- | --- |
| [001-stack](docs/adr/001-stack.md) | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16, React + TS | Requires Docker/Postgres locally instead of zero-setup SQLite |
| [002-layering-and-clock](docs/adr/002-layering-and-clock.md) | Layered monolith + injected `Clock` protocol | Extra `clock` parameter plumbing in services; deterministic time tests |
| [003-auth-jwt](docs/adr/003-auth-jwt.md) | Stateless HS256 JWT in `Authorization: Bearer` header | Cannot revoke individual tokens before 60-minute expiry without a denylist |
| [004-search-and-pagination](docs/adr/004-search-and-pagination.md) | Offset pagination (`page`, `page_size`, `total`) + search indexes | `OFFSET` degrades at very deep page numbers vs. keyset cursors |
| [005-concurrency](docs/adr/005-concurrency.md) | Atomic conditional `UPDATE` inside one transaction | Requires careful rollback on post-update `Idempotency-Key` conflicts |
| [006-spa-token-storage](docs/adr/006-spa-token-storage.md) | `localStorage` in the React SPA | Vulnerable to XSS compared to `HttpOnly` refresh cookies |
| [007-rate-limiting-and-error-format](docs/adr/007-rate-limiting-and-error-format.md) | `{code, message, details, request_id}` envelope + in-memory fixed-window limiter | Rate limits are per-process until swapped with Redis |

### Problems I Ran Into
- **Overselling race:** My initial naive read-check-write code allowed **35 of 50** concurrent `tickets=1` requests to succeed on a 10-seat event (`d1f6e80`). Switching to an atomic conditional `UPDATE` in PostgreSQL (`9d8d939`) brought it to **20/20** consecutive passing runs (10 confirmed, 40 `409`).
- **Idempotent retries under concurrency:** Two identical retries racing simultaneously both pass the initial `SELECT` check. Wrapping the seat decrement, booking insert, and `idempotency_keys` insert in one transaction lets PostgreSQL's `UNIQUE(user_id, key)` reject the loser, roll back its seat decrement, and return the winner's booking.
- **Testing time with `Clock`:** PyJWT validates `iat` against wall-clock time by default, which rejected tokens minted with a future `FrozenClock` until I disabled wall-clock `iat` verification and checked `exp` against `clock.now()`. Also, advancing `FrozenClock` by 2 hours in a booking-cancellation test expired the test's 60-minute JWT mid-test.
- **Money as `Decimal`:** Returning Pydantic `422` validation errors for `Decimal >= 0` constraints crashed Starlette's `JSONResponse` (`Object of type Decimal is not JSON serializable`) until I wrapped error details in `jsonable_encoder` (`c39ccfb`).

---

## API Reference

Full interactive OpenAPI schema is available at `/docs` when the backend is running. All error responses share `{code, message, details, request_id}` and echo `X-Request-ID`.

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Liveness probe |
| `GET` | `/ready` | Public | Readiness probe (`SELECT 1` on Postgres) |
| `POST` | `/api/auth/register` | Public | Register a `user` account (rate-limited) |
| `POST` | `/api/auth/login` | Public | Login and receive JWT + expiry (rate-limited) |
| `GET` | `/api/auth/me` | User | Return current authenticated user |
| `POST` | `/api/events` | Admin | Create an event (`409` on duplicate `event_code`) |
| `GET` | `/api/events` | User | List upcoming events sorted by date ascending |
| `GET` | `/api/events/search` | User | Search upcoming events with filters + pagination |
| `PUT` | `/api/events/:id` | Admin | Update an upcoming event |
| `DELETE` | `/api/events/:id` | Admin | Delete an event (`409` if bookings exist) |
| `POST` | `/api/events/:id/add-seats` | Admin | Atomically add `seats >= 1` |
| `POST` | `/api/events/:id/book` | User | Book `tickets >= 1` (optional `Idempotency-Key`, rate-limited) |
| `GET` | `/api/bookings/me` | User | List own bookings newest-first with `cancellable` |
| `POST` | `/api/bookings/:id/cancel` | Owner | Cancel own booking before start time and return seats |

---

## Business Rules Mapped to Tests

See the complete requirement-to-test mapping in [docs/SPEC.md](docs/SPEC.md#traceability-matrix).

---

## How to Read the Git History

Every backend feature and frontend flow was developed Red -> Green:
1. **Auth & Guards:** `23a888a` (failing auth/RBAC tests) -> `57bff2a` (JWT, `AuthService`, guards)
2. **Events & Real Bug Fix:** `af18869` (failing create/list tests) -> `f4c165f` (events router/service/repo) -> `c39ccfb` (`jsonable_encoder` fix for `Decimal` 422s)
3. **Concurrency Proof & Fix:** `d1f6e80` (reproduced 35/50 oversell) -> `9d8d939` (atomic SQL `UPDATE`s)

---

## Test Report

| Suite | Command | Last Verified Result |
| --- | --- | --- |
| Backend unit tests | `cd backend && uv run pytest tests/unit/` | **15 passed** |
| Backend lint & types | `cd backend && uv run ruff check . && uv run mypy app tests scripts` | **0 errors** across 58 files |
| Backend full suite (Postgres 16) | `docker compose up -d db-test --wait && cd backend && uv run pytest --cov=app --cov-report=term-missing` | **60 passed, 95% coverage** |
| Concurrency stress loop | `cd backend && 1..20 \| % { uv run pytest tests/integration/test_concurrency.py -q }` | **20/20 runs passed** |
| Frontend unit/component tests | `cd frontend && npm test` | **11 passed across 4 files** |
| Frontend typecheck & lint | `cd frontend && npm run typecheck && npm run lint` | **0 errors** |
| Playwright E2E smoke | `cd frontend && npm run test:e2e` | **2 passed (10.7s)** against live FastAPI + Postgres 16 + Vite |

---

## Setup Without Docker

### Backend
Requires Python 3.12, `uv`, and a running PostgreSQL 16 instance:
```bash
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

### Frontend
Requires Node 20+:
```bash
cd frontend
npm install
npm run dev
```

### Environment Variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/event_booking` | Primary Postgres connection string |
| `TEST_DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5433/event_booking_test` | Test Postgres connection string |
| `JWT_SECRET` | `dev-secret-change-in-production` | HS256 signing key |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Access token lifetime |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Allowed SPA origins |
| `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` | `10` / `20` | SQLAlchemy connection pool sizing |
| `DB_STATEMENT_TIMEOUT_MS` | `5000` | Per-statement Postgres timeout |
| `RATE_LIMIT_AUTH_REQUESTS` | `10` | Auth requests allowed per 60s window |
| `RATE_LIMIT_BOOK_REQUESTS` | `20` | Booking requests allowed per 60s window |

---

## What I Would Do at 10x and 100x

At 10x, I would add a PostgreSQL read replica for event browsing/search and move rate limiting and hot-event caching into Redis. At 100x, I would shard writes by `event_id`, introduce a waiting room for flash-sale spikes, and move confirmation notifications onto a transactional outbox + worker queue. See [docs/SCALING.md](docs/SCALING.md) for triggers, trade-offs, and architecture diagrams.

---

## Security Notes, Assumptions, and Limitations

- **Token storage:** JWTs are stored in `localStorage` (documented XSS trade-off in [ADR-006](docs/adr/006-spa-token-storage.md)).
- **Admin bootstrap:** `POST /api/auth/register` ignores any client-supplied `role`; admins are seeded only via `python -m app.seed_admin`.
- **Rate limiter scope:** `InMemoryFixedWindowLimiter` is per-process and resets on restart.
- **Known gaps:** `prompts/` contains the primary session transcript (`session-01.jsonl`); add any separate chat export if used. Free-tier Render backend spins down after inactivity (~50s cold start).

---

## My AI Usage

I used **Gemini** as a pair-programming assistant while building this project, with raw session transcripts stored in [prompts/](prompts/). Early commits used a template co-author trailer; the workflow and architecture decisions were driven by `docs/SPEC.md` and the ADRs.

**How I used it:**
- Drafting `docs/SPEC.md`, ADRs, and edge-case matrices before writing code.
- Writing failing Red tests first (auth, search filters, concurrency race, React component specs) and scaffolding boilerplate.
- Reviewing `ruff`, `mypy --strict`, and PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)` output.

**Where AI was wrong or over-complicated and what I changed:**
- The validation error handler crashed with `TypeError: Object of type Decimal is not JSON serializable` on `ticket_price >= 0` constraints until a real Postgres test caught it and I added `jsonable_encoder` (`c39ccfb`).
- The initial JWT decoder let PyJWT validate `iat` against wall-clock time instead of the injected `FrozenClock`, breaking deterministic expiry tests (`db0c94b`).
- Advancing `FrozenClock` by 2 hours in `test_my_bookings_isolation_newest_first_and_cancellable_clock` unintentionally expired the test's 60-minute JWT mid-test (`0952ec2` -> `690faa3`).
- Vitest initially picked up Playwright's `e2e/smoke.spec.ts` until `vite.config.ts` scoped Vitest to `src/test/**/*.test.{ts,tsx}` (`641b408`).

Working in small Red-Green parts with a written spec and ADRs kept the assistant focused and made every diff easy to review line by line. Running real PostgreSQL, `mypy --strict`, `ruff`, and Playwright after each change mattered most—automated checks caught the `Decimal` 422 crash, the PyJWT clock mismatch, and the naive oversell race before anything shipped. Next time I would start Docker and capture live E2E screenshots earlier in the frontend phase rather than at the end.

---

## Screenshots

Real screenshots captured via Playwright (`npm run test:e2e`) against the live local stack:

- **Sign-in:** ![Sign-in](docs/screenshots/01-login.png)
- **Upcoming Events:** ![Upcoming Events](docs/screenshots/02-events-list.png)
- **Search Results:** ![Search Results](docs/screenshots/03-search-results.png)
- **Booking Modal:** ![Booking Modal](docs/screenshots/04-booking-modal.png)
- **My Bookings:** ![My Bookings](docs/screenshots/05-my-bookings.png)
- **Admin Console:** ![Admin Console](docs/screenshots/06-admin-panel.png)
- **Mobile (375px):** ![Mobile 375px](docs/screenshots/07-mobile-375px.png)
