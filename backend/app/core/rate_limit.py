import math
import threading
from datetime import datetime
from typing import Annotated, Protocol

from fastapi import Depends, Request, status

from app.core.clock import Clock, get_clock
from app.core.config import Settings
from app.core.deps import get_app_settings
from app.core.errors import AppError


class RateLimiterProtocol(Protocol):
    def check(
        self,
        key: str,
        *,
        limit: int,
        window_seconds: int,
        now: datetime,
    ) -> int | None: ...


class InMemoryFixedWindowLimiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: dict[tuple[str, int], int] = {}

    def check(
        self,
        key: str,
        *,
        limit: int,
        window_seconds: int,
        now: datetime,
    ) -> int | None:
        epoch = now.timestamp()
        window_id = int(epoch // window_seconds)
        with self._lock:
            # Prune stale windows opportunistically to bound memory.
            if len(self._buckets) > 10_000:
                self._buckets = {
                    k: v for k, v in self._buckets.items() if k[1] >= window_id - 1
                }
            bucket_key = (key, window_id)
            count = self._buckets.get(bucket_key, 0) + 1
            self._buckets[bucket_key] = count
            if count > limit:
                window_end = (window_id + 1) * window_seconds
                return max(1, math.ceil(window_end - epoch))
            return None


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def _enforce_rate_limit(
    request: Request,
    *,
    scope: str,
    limit: int,
    window_seconds: int,
    clock: Clock,
) -> None:
    limiter: RateLimiterProtocol = request.app.state.rate_limiter
    key = f"{scope}:{_client_ip(request)}"
    retry_after = limiter.check(
        key,
        limit=limit,
        window_seconds=window_seconds,
        now=clock.now(),
    )
    if retry_after is not None:
        raise AppError(
            message="Too many requests, please try again later",
            code="RATE_LIMIT_EXCEEDED",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(retry_after)},
        )


def limit_auth(
    request: Request,
    settings: Annotated[Settings, Depends(get_app_settings)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> None:
    _enforce_rate_limit(
        request,
        scope="auth",
        limit=settings.rate_limit_auth_requests,
        window_seconds=settings.rate_limit_auth_window_seconds,
        clock=clock,
    )


def limit_book(
    request: Request,
    settings: Annotated[Settings, Depends(get_app_settings)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> None:
    _enforce_rate_limit(
        request,
        scope="book",
        limit=settings.rate_limit_book_requests,
        window_seconds=settings.rate_limit_book_window_seconds,
        clock=clock,
    )
