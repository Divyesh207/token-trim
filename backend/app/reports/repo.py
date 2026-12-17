"""Saved reports and leads: Postgres (Neon) in production, in memory for local development and tests.

Reports and leads are separate tables on purpose. A report holds only the workload and the
engine's result, so the public page can be built from it without ever touching an email or a
company name; contact details live only in `leads`.
"""

from __future__ import annotations

import json
import secrets
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import lru_cache
from typing import Any, Literal, Protocol

from app.core.config import get_settings
from app.core.db import connect

LeadKind = Literal["save_report", "meterline_call", "price_alert"]
EmailStatus = Literal["pending", "sent", "failed", "not_configured", "limited", "skipped"]

#: 8 random bytes -> 11 URL-safe characters (64 bits), so report URLs can't be guessed or enumerated.
REPORT_ID_BYTES = 8
REPORT_ID_LENGTH = 11


def new_report_id() -> str:
    return secrets.token_urlsafe(REPORT_ID_BYTES)


def is_report_id(value: str) -> bool:
    return len(value) == REPORT_ID_LENGTH and all(c.isalnum() or c in "-_" for c in value) and value.isascii()


@dataclass(frozen=True)
class NewReport:
    pricing_version: str
    tiers_version: str
    workload: dict[str, Any]
    result: dict[str, Any]
    current_monthly: float
    monthly_savings: float
    verdict: str
    creator_key: str


@dataclass(frozen=True)
class StoredReport:
    id: str
    created_at: datetime
    pricing_version: str
    workload: dict[str, Any]
    result: dict[str, Any]


@dataclass(frozen=True)
class NewLead:
    report_id: str
    kind: LeadKind
    email: str
    company: str | None
    role: str | None
    spend_band: str | None
    client_key: str


@dataclass
class _MemoryLead:
    lead: NewLead
    id: int
    email_status: str = "pending"
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class ReportRepo(Protocol):
    def create_report(self, report: NewReport) -> str:
        """Store a report under a new random id and return the id."""

    def get_report(self, report_id: str) -> StoredReport | None: ...

    def add_lead(self, lead: NewLead) -> int | None:
        """Store a lead. Returns its id, or None if this email already asked for this on this report."""

    def set_email_status(self, lead_id: int, status: EmailStatus) -> None: ...

    def companies_for_report(self, report_id: str) -> list[str]:
        """Company names given on this report's leads, so the public page can redact them."""


class MemoryReportRepo:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.reports: dict[str, tuple[NewReport, datetime]] = {}
        self.leads: list[_MemoryLead] = []

    def create_report(self, report: NewReport) -> str:
        with self._lock:
            report_id = new_report_id()
            while report_id in self.reports:
                report_id = new_report_id()
            self.reports[report_id] = (report, datetime.now(UTC))
            return report_id

    def get_report(self, report_id: str) -> StoredReport | None:
        with self._lock:
            found = self.reports.get(report_id)
        if found is None:
            return None
        report, created = found
        return StoredReport(report_id, created, report.pricing_version, report.workload, report.result)

    def add_lead(self, lead: NewLead) -> int | None:
        with self._lock:
            for existing in self.leads:
                old = existing.lead
                if (old.report_id, old.kind, old.email) == (lead.report_id, lead.kind, lead.email):
                    return None
            self.leads.append(_MemoryLead(lead, id=len(self.leads) + 1))
            return len(self.leads)

    def set_email_status(self, lead_id: int, status: EmailStatus) -> None:
        with self._lock:
            self.leads[lead_id - 1].email_status = status

    def companies_for_report(self, report_id: str) -> list[str]:
        with self._lock:
            return [m.lead.company for m in self.leads if m.lead.report_id == report_id and m.lead.company]


class PostgresReportRepo:
    def __init__(self, dsn: str) -> None:
        self._dsn = dsn

    def create_report(self, report: NewReport) -> str:
        with connect(self._dsn) as conn:
            for _ in range(5):  # a collision in 2^64 is astronomically unlikely; retry anyway
                report_id = new_report_id()
                row = conn.execute(
                    """
                    INSERT INTO reports (id, pricing_version, tiers_version, workload, result,
                                         current_monthly, monthly_savings, verdict, creator_key)
                    VALUES (%s, %s, %s, %s::jsonb, %s::jsonb, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                    RETURNING id
                    """,
                    (
                        report_id,
                        report.pricing_version,
                        report.tiers_version,
                        json.dumps(report.workload),
                        json.dumps(report.result),
                        round(report.current_monthly, 2),
                        round(report.monthly_savings, 2),
                        report.verdict,
                        report.creator_key,
                    ),
                ).fetchone()
                if row:
                    return str(row[0])
        raise RuntimeError("could not allocate a report id")

    def get_report(self, report_id: str) -> StoredReport | None:
        with connect(self._dsn) as conn:
            row = conn.execute(
                "SELECT id, created_at, pricing_version, workload, result FROM reports WHERE id = %s",
                (report_id,),
            ).fetchone()
        if row is None:
            return None
        return StoredReport(str(row[0]), row[1], str(row[2]), dict(row[3]), dict(row[4]))

    def add_lead(self, lead: NewLead) -> int | None:
        with connect(self._dsn) as conn:
            row = conn.execute(
                """
                INSERT INTO leads (report_id, kind, email, company, role, spend_band, client_key)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (report_id, kind, email) DO NOTHING
                RETURNING id
                """,
                (
                    lead.report_id,
                    lead.kind,
                    lead.email,
                    lead.company,
                    lead.role,
                    lead.spend_band,
                    lead.client_key,
                ),
            ).fetchone()
        return int(row[0]) if row else None

    def set_email_status(self, lead_id: int, status: EmailStatus) -> None:
        with connect(self._dsn) as conn:
            conn.execute("UPDATE leads SET email_status = %s WHERE id = %s", (status, lead_id))

    def companies_for_report(self, report_id: str) -> list[str]:
        with connect(self._dsn) as conn:
            rows = conn.execute(
                "SELECT DISTINCT company FROM leads WHERE report_id = %s AND company IS NOT NULL",
                (report_id,),
            ).fetchall()
        return [str(r[0]) for r in rows]


@lru_cache
def _memory_repo() -> MemoryReportRepo:
    return MemoryReportRepo()


@lru_cache
def _postgres_repo(dsn: str) -> PostgresReportRepo:
    return PostgresReportRepo(dsn)


def get_report_repo() -> ReportRepo | None:
    """Where reports live, or None in production without a database (saving is switched off)."""
    settings = get_settings()
    if settings.database_url:
        return _postgres_repo(settings.database_url)
    if settings.is_production:
        return None
    return _memory_repo()
