# ADR-006: SPA Token Storage

## Context
The React SPA needs to persist the JWT returned by `POST /api/auth/login` across page reloads and attach it as `Authorization: Bearer <token>` on protected API calls.

## Options
1. **`localStorage` + `Authorization: Bearer` header (chosen)**
2. **In-memory React state only** (lost on every browser refresh)
3. **`HttpOnly; SameSite=Lax` cookies** (requires backend cookie-setting login/logout endpoints and CSRF protection)

## Decision
Store `{ token, user }` in `localStorage` via a small auth storage helper, attach `Authorization: Bearer <token>` in the central API client, and clear storage immediately on logout or any `401` response.

## Consequences & Trade-offs
- **Honest XSS trade-off:** Any JavaScript running on the origin (e.g., an XSS vulnerability or compromised third-party script) can read `localStorage` and exfiltrate the JWT. We mitigate this by avoiding `dangerouslySetInnerHTML`, keeping dependencies minimal, and using a 60-minute token expiry.
- For a production system handling payments or long-lived sessions, we would migrate to short-lived in-memory access tokens paired with an `HttpOnly` refresh cookie.
