"""The public version of a saved report: what anyone with the link sees.

The report row never holds an email or a company name (those live in `leads`). Line labels are
free text the visitor typed, though, so a label like "Acme support bot" could leak the company
named on the lead form. Labels are redacted here: any company named on one of the report's
leads, and anything shaped like an email address, is replaced before the report leaves the server.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from pydantic import BaseModel

from app.engine.types import Workload, WorkloadReport
from app.reports.repo import StoredReport

EMAIL_RE = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
REDACTED_COMPANY = "[company]"
REDACTED_EMAIL = "[email]"


class PublicReport(BaseModel):
    id: str
    created_at: datetime
    pricing_version: str
    workload: Workload
    report: WorkloadReport


def redact(text: str | None, companies: list[str]) -> str | None:
    if text is None:
        return None
    out = EMAIL_RE.sub(REDACTED_EMAIL, text)
    for company in sorted({c.strip() for c in companies if len(c.strip()) >= 2}, key=len, reverse=True):
        out = re.sub(re.escape(company), REDACTED_COMPANY, out, flags=re.IGNORECASE)
    return out


def _redact_labels(lines: list[dict[str, Any]], companies: list[str]) -> list[dict[str, Any]]:
    return [{**line, "label": redact(line.get("label"), companies)} for line in lines]


def public_report(stored: StoredReport, companies: list[str]) -> PublicReport:
    workload = dict(stored.workload)
    result = dict(stored.result)
    workload["lines"] = _redact_labels(list(workload.get("lines", [])), companies)
    result["lines"] = _redact_labels(list(result.get("lines", [])), companies)
    return PublicReport(
        id=stored.id,
        created_at=stored.created_at,
        pricing_version=stored.pricing_version,
        workload=Workload.model_validate(workload),
        report=WorkloadReport.model_validate(result),
    )
