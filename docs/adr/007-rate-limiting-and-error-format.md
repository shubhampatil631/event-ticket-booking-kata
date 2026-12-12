# ADR-007: Central Error Envelope and In-Process Rate Limiting

## Context
Clients and tests need predictable error payloads across domain errors, Pydantic validation failures, and auth rejections. Auth and booking endpoints also need abuse protection without adding Redis to the local stack.

## Decision
1. **Error Envelope:** Every error returns `{code, message, details, request_id}` via `AppError`, `RequestValidationError`, and `HTTPException` handlers in `app/core/errors.py`, echoing `X-Request-ID`.
2. **Rate Limiter:** Use `InMemoryFixedWindowLimiter` behind `RateLimiterProtocol` on `register`, `login`, and `book`, returning `429` with `Retry-After` using the injected `Clock`.

## Consequences
- Frontend and tests parse one error shape everywhere.
- In-memory rate limits reset on process restart and are per-worker; `RateLimiterProtocol` lets Redis replace it without changing routes.
