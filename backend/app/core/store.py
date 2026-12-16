"""Shared state for abuse protection: rate-limit counters and the daily LLM spend ledger.

Two implementations behind one small interface:

- PostgresStore (Neon in production). Counters and the ledger live in the database, so
  limits hold across every serverless instance. Each operation is one atomic statement.
- MemoryStore for local development and tests. It is per-process, so it is never used in
  production: without DATABASE_URL in production the AI intake is switched off instead
  (fail closed), and the manual form keeps working.
"""

from __future__ import annotations

import random
import threading
import time
from datetime import UTC, datetime
from functools import lru_cache
from typing import TYPE_CHECKING, Any, Protocol

from app.core.config import get_settings

if TYPE_CHECKING:
    import psycopg

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS rate_limit_counters (
    bucket      text PRIMARY KEY,
    hits        integer NOT NULL,
    expires_at  timestamptz NOT NULL
);
CREATE INDEX IF NOT EXISTS rate_limit_counters_expires_idx ON rate_limit_counters (expires_at);

CREATE TABLE IF NOT EXISTS llm_spend_daily (
    day            date PRIMARY KEY,
    committed_usd  numeric(12, 6) NOT NULL DEFAULT 0,
    calls          integer NOT NULL DEFAULT 0,
    updated_at     timestamptz NOT NULL DEFAULT now()
);
"""


def utc_day() -> str:
    return datetime.now(UTC).date().isoformat()


class Store(Protocol):
    def hit(self, bucket: str, ttl_seconds: int) -> int:
        """Count one hit in a fixed-window bucket and return the bucket's total."""

    def reserve_spend(self, day: str, amount_usd: float, cap_usd: float) -> bool:
        """Atomically add amount to the day's committed spend if it stays within cap."""

    def adjust_spend(self, day: str, delta_usd: float) -> None:
        """Correct a reservation once the real cost is known (delta is usually negative)."""

    def spend(self, day: str) -> float:
        """Committed spend for the day."""


class MemoryStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, tuple[int, float]] = {}
        self._spend: dict[str, float] = {}

    def hit(self, bucket: str, ttl_seconds: int) -> int:
        now = time.monotonic()
        with self._lock:
            count, expires = self._hits.get(bucket, (0, now + ttl_seconds))
            if expires <= now:
                count, expires = 0, now + ttl_seconds
            self._hits[bucket] = (count + 1, expires)
            return count + 1

    def reserve_spend(self, day: str, amount_usd: float, cap_usd: float) -> bool:
        with self._lock:
            committed = self._spend.get(day, 0.0)
            if committed + amount_usd > cap_usd:
                return False
            self._spend[day] = committed + amount_usd
            return True

    def adjust_spend(self, day: str, delta_usd: float) -> None:
        with self._lock:
            self._spend[day] = max(0.0, self._spend.get(day, 0.0) + delta_usd)

    def spend(self, day: str) -> float:
        with self._lock:
            return self._spend.get(day, 0.0)


class PostgresStore:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn
        self._schema_ready = False

    def _connect(self) -> psycopg.Connection[tuple[Any, ...]]:
        import psycopg  # imported lazily so tests and local dev never need a database

        conn = psycopg.connect(self._dsn, autocommit=True, connect_timeout=5)
        if not self._schema_ready:
            conn.execute(SCHEMA_SQL)
            self._schema_ready = True
        return conn

    def hit(self, bucket: str, ttl_seconds: int) -> int:
        with self._connect() as conn:
            row = conn.execute(
                """
                INSERT INTO rate_limit_counters (bucket, hits, expires_at)
                VALUES (%s, 1, now() + make_interval(secs => %s))
                ON CONFLICT (bucket) DO UPDATE SET hits = rate_limit_counters.hits + 1
                RETURNING hits
                """,
                (bucket, ttl_seconds),
            ).fetchone()
            if random.random() < 0.02:  # noqa: S311 - housekeeping, not security
                conn.execute("DELETE FROM rate_limit_counters WHERE expires_at < now()")
        return int(row[0]) if row else 1

    def reserve_spend(self, day: str, amount_usd: float, cap_usd: float) -> bool:
        if amount_usd > cap_usd:
            return False
        with self._connect() as conn:
            row = conn.execute(
                """
                INSERT INTO llm_spend_daily (day, committed_usd, calls) VALUES (%s, %s, 1)
                ON CONFLICT (day) DO UPDATE
                    SET committed_usd = llm_spend_daily.committed_usd + EXCLUDED.committed_usd,
                        calls = llm_spend_daily.calls + 1,
                        updated_at = now()
                    WHERE llm_spend_daily.committed_usd + EXCLUDED.committed_usd <= %s
                RETURNING committed_usd
                """,
                (day, amount_usd, cap_usd),
            ).fetchone()
        return row is not None

    def adjust_spend(self, day: str, delta_usd: float) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE llm_spend_daily SET committed_usd = GREATEST(committed_usd + %s, 0), "
                "updated_at = now() WHERE day = %s",
                (delta_usd, day),
            )

    def spend(self, day: str) -> float:
        with self._connect() as conn:
            row = conn.execute("SELECT committed_usd FROM llm_spend_daily WHERE day = %s", (day,)).fetchone()
        return float(row[0]) if row else 0.0


@lru_cache
def _memory_store() -> MemoryStore:
    return MemoryStore()


def get_store() -> Store | None:
    """The store for this environment, or None when limits can't be enforced (fail closed)."""
    settings = get_settings()
    if settings.database_url:
        return _postgres_store(settings.database_url)
    if settings.is_production:
        return None
    return _memory_store()


@lru_cache
def _postgres_store(dsn: str) -> PostgresStore:
    return PostgresStore(dsn)
