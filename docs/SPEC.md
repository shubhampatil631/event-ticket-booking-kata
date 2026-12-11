# Event Ticket Booking System — Specification

## Overview
A full-stack Event Ticket Booking System built for the Incubyte Software Craftsperson assessment. Users register, authenticate with JWTs, browse and search upcoming events, book tickets, and cancel bookings before an event starts. Admins create, update, and delete events and add seats.

---

## User Stories & Acceptance Criteria

### 1. Authentication & Authorization
- **US-1.1 User Registration (`POST /api/auth/register`)**
  - *As a* visitor, *I want* to register with name, email, and password *so that* I can log in and book tickets.
  - **Acceptance Criteria:**
    - Validates non-empty name, valid email format, and password length ($\ge 8$ chars).
    - Always assigns the `user` role (ignores or rejects any role field in payload).
    - Rejects duplicate email with `409 Conflict`.
    - Returns `201 Created` with user summary (excluding password hash).

- **US-1.2 User Login (`POST /api/auth/login`)**
  - *As a* registered user, *I want* to log in with email and password *so that* I receive a JWT access token.
  - **Acceptance Criteria:**
    - Verifies password against stored hash.
    - Returns `200 OK` with `{ "access_token": "...", "token_type": "bearer" }` and user info (`id`, `name`, `email`, `role`).
    - Returns `401 Unauthorized` for invalid credentials without revealing whether email exists.

- **US-1.3 Protected Endpoints**
  - **Acceptance Criteria:**
    - All `/api/events*` and `/api/bookings*` endpoints require a valid Bearer JWT (`401 Unauthorized` if missing/invalid/expired).
    - Admin-only endpoints (`POST /api/events`, `PUT /api/events/:id`, `DELETE /api/events/:id`, `POST /api/events/:id/add-seats`) return `403 Forbidden` for non-admin users.

### 2. Events Management (Admin & User)
- **US-2.1 Create Event (`POST /api/events` — Admin only)**
  - **Acceptance Criteria:**
    - Requires `event_code`, `name`, `venue`, `category`, `event_datetime` (UTC), `ticket_price` ($\ge 0$, `NUMERIC(10,2)`), and `seats_available` ($\ge 0$ integer).
    - Rejects duplicate `event_code` with `409 Conflict`.
    - Rejects `event_datetime` in the past ($\le$ current time) with `422 Unprocessable Entity`.
    - Returns `201 Created` with the created event.

- **US-2.2 List Upcoming Events (`GET /api/events` — Protected)**
  - **Acceptance Criteria:**
    - Returns only events where `event_datetime > now()`, ordered by `event_datetime` ascending.
    - Supports `page` ($\ge 1$, default `1`) and `page_size` ($1..100$, default `20`) pagination, returning `{items, page, page_size, total}`.

- **US-2.3 Search Events (`GET /api/events/search` — Protected)**
  - **Acceptance Criteria:**
    - Filters upcoming events by optional query params: `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, `max_price`.
    - Returns `200 OK` with matching upcoming events ordered by `event_datetime` ascending.

- **US-2.4 Update Event (`PUT /api/events/:id` — Admin only)**
  - **Acceptance Criteria:**
    - Supports partial or full updates (omitted fields remain unchanged); returns `404 Not Found` if event does not exist.
    - Rejects duplicate `event_code` (belonging to a different event) with `409 Conflict`.
    - Rejects `seats_available < 0` or `ticket_price < 0` with `422`.
    - Rejects editing an event that has already started, or moving `event_datetime` into the past.

- **US-2.5 Delete Event (`DELETE /api/events/:id` — Admin only)**
  - **Acceptance Criteria:**
    - Deletes an event with no bookings and returns `204 No Content`.
    - Returns `404 Not Found` if event does not exist.
    - Rejects deletion with `409 Conflict` if the event has existing bookings.

- **US-2.6 Add Seats (`POST /api/events/:id/add-seats` — Admin only)**
  - **Acceptance Criteria:**
    - Accepts `{ "seats": <int> }` where `seats >= 1`.
    - Atomically increments `seats_available` by `seats` and returns updated event (`200 OK`).
    - Rejects `seats < 1` with `422` and non-existent event with `404`.

### 3. Bookings & Cancellations
- **US-3.1 Book Tickets (`POST /api/events/:id/book` — Protected)**
  - **Acceptance Criteria:**
    - Accepts `{ "tickets": <int> }` where `tickets >= 1` (whole number).
    - Rejects booking if event does not exist (`404`).
    - Rejects booking if `event_datetime <= now()` (`409 Conflict`).
    - Rejects booking if `tickets > seats_available` (`409 Conflict`) without modifying `seats_available`.
    - Decrements `seats_available` by `tickets` inside a DB transaction using row-level locking (`SELECT ... FOR UPDATE`).
    - Creates booking with `total_price = ticket_price * tickets` (snapshotted at booking time), `booked_at = now()`, and `status = 'confirmed'`.
    - Returns `201 Created` with booking details.

- **US-3.2 View My Bookings (`GET /api/bookings/me` — Protected)**
  - **Acceptance Criteria:**
    - Returns all bookings belonging to the logged-in user (with event summary), ordered newest first.

- **US-3.3 Cancel Booking (`POST /api/bookings/:id/cancel` — Protected)**
  - **Acceptance Criteria:**
    - Returns `404 Not Found` if booking does not exist.
    - Returns `403 Forbidden` if booking belongs to a different user.
    - Returns `409 Conflict` if booking is already `cancelled`.
    - Returns `409 Conflict` if `event_datetime <= now()` (event has already started).
    - Marks booking as `cancelled` and atomically adds `booking.tickets` back to `event.seats_available`.
    - Returns `200 OK` with updated booking.

### 4. Frontend SPA Requirements
- React + TypeScript + Tailwind SPA communicating with the REST API.
- Login and Registration pages with inline validation and clear server error display.
- Upcoming Events dashboard with search/filter controls (name, venue, category, date range, price range).
- Booking action per event allowing ticket quantity selection; disabled when `seats_available === 0` or event has started.
- "My Bookings" page showing booking status, snapshotted total price, and a "Cancel" button only on `confirmed` bookings for events that have not started.
- Admin UI (visible to admins) to create, edit, delete events, and add seats.

---

## Decisions on Ambiguous Points

1. **Deleting an event that has bookings:** Reject `DELETE /api/events/:id` with `409 Conflict` when any booking row references the event. Silently cascading deletes would destroy user booking/payment history.
2. **Reducing capacity below booked seats:** `seats_available` models remaining bookable seats, not gross venue capacity. `PUT /api/events/:id` enforces `seats_available >= 0` and does not retroactively invalidate existing confirmed bookings.
3. **Editing past events:** Reject `PUT /api/events/:id` with `409 Conflict` if the event's current `event_datetime <= clock.now()`, and reject setting a new `event_datetime <= clock.now()` with `422 Unprocessable Entity`. Past events are historical records.
4. **403 vs 404 when cancelling someone else's booking:** Return `404 Not Found` if the booking ID does not exist, and `403 Forbidden` if it exists but belongs to another user. This matches the rule ("only the user who made it") and keeps authorization failures distinct from missing resources.
5. **Cancelling exactly at start time:** Disallowed. "Before the event starts" is strictly `clock.now() < event.event_datetime`. At `clock.now() >= event.event_datetime`, cancellation returns `409 Conflict`.
6. **What "upcoming" means:** Strictly `event_datetime > clock.now()` in UTC.
7. **Search filter semantics:** All provided query parameters combine with logical `AND` over upcoming events (`event_datetime > clock.now()`):
   - `name`, `venue`: case-insensitive substring (`ILIKE %value%`)
   - `category`: case-insensitive exact match
   - `date_from`, `date_to`: inclusive UTC bounds on `event_datetime`
   - `min_price`, `max_price`: inclusive bounds on `ticket_price`
8. **Error format:** All error responses use a consistent JSON body:
   ```json
   {
     "code": "MACHINE_READABLE_CODE",
     "message": "Human-readable explanation",
     "details": null,
     "request_id": "uuid-or-header"
   }
   ```
   (Validation errors preserve Pydantic's error list in `details` with `"code": "VALIDATION_ERROR"`.)

---

## Traceability Matrix

| Requirement | Test Name(s) |
| --- | --- |
| Health check (`GET /health`, `GET /ready`) | `test_health_liveness_returns_ok`, `test_ready_returns_ok_when_db_is_up` |
| US-1.1 User registration | `test_register_returns_user_without_password_hash`, `test_register_duplicate_email_returns_409`, `test_register_email_is_case_insensitive`, `test_register_invalid_payloads_return_422`, `test_register_ignores_client_supplied_role`, `test_service_register_normalizes_email_and_forces_user_role`, `test_service_register_duplicate_raises_409` |
| US-1.2 User login & JWT | `test_login_returns_token_and_expiry`, `test_login_wrong_password_and_unknown_email_return_identical_401`, `test_login_malformed_body_returns_422`, `test_create_and_decode_access_token`, `test_service_login_unknown_and_wrong_password_identical_401` |
| US-1.3 Protected & Admin RBAC | `test_token_errors_return_401_standard_format`, `test_require_user_and_require_admin_guards`, `test_decode_expired_token_raises_401`, `test_decode_tampered_token_raises_401`, `test_seed_admin_creates_admin_when_missing`, `test_seed_admin_is_idempotent` |
| US-2.1 Create event & unique code | `test_create_event_success_admin`, `test_create_event_normalizes_offset_datetime_to_utc`, `test_create_event_requires_admin_and_auth`, `test_create_event_duplicate_code_returns_409`, `test_create_event_validation_errors_return_422`, `test_event_service_create_and_duplicate_code` |
| US-2.2 List upcoming events | `test_list_upcoming_events_filters_past_and_boundary_and_paginates`, `test_list_events_rejects_invalid_pagination` |
| US-2.3 Search events | `test_search_events_filters_individually_and_combined`, `test_search_events_empty_results_return_200`, `test_search_events_invalid_ranges_return_422` |
| US-2.4 Update event | `test_update_event_success_and_keeping_own_code`, `test_update_event_auth_404_and_duplicate_code_409`, `test_update_past_event_or_moving_to_past_rejected`, `test_event_service_update_and_delete_rules` |
| US-2.5 Delete event | `test_delete_event_success_and_404`, `test_delete_event_with_bookings_returns_409`, `test_event_service_update_and_delete_rules` |
| US-2.6 Add seats | `test_add_seats_success_and_with_existing_bookings`, `test_add_seats_requires_admin_and_validates_payload` |
| US-3.1 Book tickets & concurrency | `test_book_tickets_success_and_price_snapshot`, `test_book_tickets_strict_integer_validation_leaves_seats_unchanged`, `test_book_tickets_capacity_boundaries_and_sold_out`, `test_book_tickets_past_exact_now_unknown_and_unauthenticated`, `test_concurrent_bookings_do_not_oversell`, `test_concurrent_cancel_vs_book_preserves_seat_invariant` |
| US-3.2 View my bookings | `test_my_bookings_isolation_newest_first_and_cancellable_clock` |
| US-3.3 Cancel booking | `test_cancel_booking_returns_seats_and_rejects_double_cancel`, `test_cancel_booking_owner_only_403_and_404`, `test_cancel_booking_at_or_after_start_time_rejected`, `test_concurrent_cancel_same_booking_returns_seats_once` |
| Idempotency (`Idempotency-Key`) | `test_idempotency_key_returns_original_booking_and_decrements_once`, `test_idempotency_key_scoped_per_user`, `test_idempotency_key_with_different_payload_returns_409`, `test_idempotency_key_concurrent_retries_decrement_once` |
| Rate limiting (`429 Retry-After`) | `test_rate_limit_on_login_register_and_book_with_frozen_clock` |
