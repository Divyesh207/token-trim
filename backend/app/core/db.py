"""Postgres (Neon) connections and the schema, created on first use by each process.

One schema for everything the app stores: rate-limit counters, the LLM spend ledger, saved
reports and leads. Every statement is idempotent (IF NOT EXISTS), so a cold serverless
instance can run it safely while another instance is serving traffic.
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING, Any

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

CREATE TABLE IF NOT EXISTS reports (
    id               text PRIMARY KEY,
    created_at       timestamptz NOT NULL DEFAULT now(),
    pricing_version  text NOT NULL,
    tiers_version    text NOT NULL,
    workload         jsonb NOT NULL,
    result           jsonb NOT NULL,
    current_monthly  numeric(14, 2) NOT NULL,
    monthly_savings  numeric(14, 2) NOT NULL,
    verdict          text NOT NULL,
    creator_key      text NOT NULL
);

CREATE TABLE IF NOT EXISTS leads (
    id            bigserial PRIMARY KEY,
    created_at    timestamptz NOT NULL DEFAULT now(),
    report_id     text NOT NULL REFERENCES reports (id) ON DELETE CASCADE,
    kind          text NOT NULL CHECK (kind IN ('save_report', 'meterline_call', 'price_alert')),
    email         text NOT NULL,
    company       text,
    role          text,
    spend_band    text,
    client_key    text NOT NULL,
    email_status  text NOT NULL DEFAULT 'pending',
    UNIQUE (report_id, kind, email)
);
CREATE INDEX IF NOT EXISTS leads_report_idx ON leads (report_id);
"""

_ready: set[str] = set()
_lock = threading.Lock()


def connect(dsn: str) -> psycopg.Connection[tuple[Any, ...]]:
    import psycopg  # imported lazily so tests and local dev never need a database

    conn = psycopg.connect(dsn, autocommit=True, connect_timeout=5)
    if dsn not in _ready:
        with _lock:
            if dsn not in _ready:
                conn.execute(SCHEMA_SQL)
                _ready.add(dsn)
    return conn
