"""Request and response shapes for saved reports and the lead form."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.engine.types import WorkloadReport
from app.reports.repo import EmailStatus, LeadKind

#: Deliberately simple: one @, no spaces, a dot in the domain. The real check is whether mail arrives.
EMAIL_RE = re.compile(
    r"^[^\s@]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,63}$"
)
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")

Role = Literal["engineer", "eng_lead", "founder", "product", "finance", "other"]
SpendBand = Literal["under_1k", "1k_5k", "5k_20k", "20k_100k", "over_100k", "not_sure"]


class CreateReportResponse(BaseModel):
    id: str
    url: str
    report: WorkloadReport


class LeadRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    report_id: str = Field(min_length=1, max_length=32)
    kind: LeadKind = "save_report"
    email: str = Field(min_length=3, max_length=254)
    company: str | None = Field(default=None, max_length=100)
    role: Role | None = None
    spend_band: SpendBand | None = None
    #: Honeypot: hidden from people and screen readers, so only bots fill it in.
    website: str | None = Field(default=None, max_length=200)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        value = value.lower()
        if not EMAIL_RE.fullmatch(value):
            raise ValueError("Enter a valid email address, like name@company.com.")
        return value

    @field_validator("company")
    @classmethod
    def _company(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = _CONTROL_RE.sub(" ", value).strip()
        return value or None


class LeadResponse(BaseModel):
    ok: bool = True
    email_status: EmailStatus
    duplicate: bool = False
    report_url: str
    message: str
