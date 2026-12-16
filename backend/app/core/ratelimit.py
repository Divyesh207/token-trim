"""Fixed-window rate limits per client, backed by the shared store."""

from __future__ import annotations

import time
from dataclasses import dataclass

from fastapi import HTTPException, status

from app.core.store import Store


@dataclass(frozen=True)
class Limit:
    name: str
    max_hits: int
    window_seconds: int


def enforce(store: Store, scope: str, client: str, limits: tuple[Limit, ...]) -> None:
    """Count this request against every limit; raise 429 with Retry-After if any is exceeded."""
    now = int(time.time())
    for limit in limits:
        window_start = now - now % limit.window_seconds
        bucket = f"{scope}:{limit.name}:{client}:{window_start}"
        hits = store.hit(bucket, limit.window_seconds)
        if hits > limit.max_hits:
            retry_after = window_start + limit.window_seconds - now
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={
                    "code": "rate_limited",
                    "message": f"Too many requests. Try again in {_human(retry_after)}, "
                    "or fill in the form by hand.",
                },
                headers={"Retry-After": str(retry_after)},
            )


def _human(seconds: int) -> str:
    if seconds < 90:
        return f"{max(seconds, 1)} seconds"
    if seconds < 5400:
        return f"{round(seconds / 60)} minutes"
    return f"{round(seconds / 3600)} hours"
