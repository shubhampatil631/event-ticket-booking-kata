# ADR-003: JWT Authentication and Token Storage

## Context
The API needs stateless authentication for protected event and booking routes, plus role-based authorization (`user` vs `admin`).

## Decision
1. **JWT Claims & Expiry:** Issue `HS256`-signed JWTs containing `sub` (user ID as string), `role` (`"user"` or `"admin"`), `iat` (issued-at Unix timestamp), and `exp` (expiration Unix timestamp, default 60 minutes from `iat`). Both `iat` and `exp` are derived from the injected `Clock`.
2. **Bearer Header:** Clients send `Authorization: Bearer <token>`.
3. **SPA Token Storage:** The React SPA stores the access token in `localStorage` and attaches it via the `Authorization` header on API requests, clearing it on logout or `401` responses.

## Trade-offs vs. HttpOnly Cookies
- **Bearer + `localStorage` pros:** Simple cross-origin setup between Vite dev server and FastAPI, works identically for curl/CLI/mobile/API clients, and requires no CSRF token plumbing.
- **Bearer + `localStorage` cons:** Vulnerable to XSS if untrusted scripts run in the origin. In a production system handling sensitive payments or long sessions, we would switch to short-lived access tokens + `HttpOnly; SameSite=Lax` refresh cookies.
