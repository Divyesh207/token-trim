"""Saved reports, the public share page and its preview image, and the lead form.

POST /api/reports        run the engine on a workload and save the result (rate limited)
GET  /api/reports/{id}   the public version: no email or company, labels redacted
GET  /r/{id}             the share page: index.html with Open Graph and X card tags
GET  /og/{id}.png        the dynamic preview image with the savings figure
POST /api/leads          email capture: save report, Meterline call, price-drop alert

Lead-form abuse protection, in order: schema validation (length limits, email shape, fixed
role and spend-band values), a honeypot field, a per-IP rate limit, one lead per email per
report and purpose, at most 3 emails a day to any one address, and a daily cap on all emails.
"""

from __future__ import annotations

import hashlib
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse

from app.core.clients import client_key
from app.core.config import get_settings
from app.core.ratelimit import Limit, enforce
from app.core.store import Store, get_store, utc_day
from app.engine.optimizer import EngineInputError, optimize_workload
from app.engine.types import Workload, WorkloadReport
from app.mailer.sender import EmailError, EmailSender, get_email_sender
from app.mailer.templates import build_email
from app.reports.og import render_og_image
from app.reports.page import public_origin, report_page
from app.reports.public import PublicReport, public_report
from app.reports.repo import EmailStatus, NewLead, NewReport, ReportRepo, get_report_repo, is_report_id
from app.reports.schema import CreateReportResponse, LeadRequest, LeadResponse

log = logging.getLogger(__name__)
router = APIRouter(tags=["reports"])

REPORT_LIMITS = (
    Limit("minute", max_hits=20, window_seconds=60),
    Limit("day", max_hits=300, window_seconds=86_400),
)
LEAD_LIMITS = (
    Limit("minute", max_hits=5, window_seconds=60),
    Limit("day", max_hits=20, window_seconds=86_400),
)
#: Stops the form being used to flood someone else's inbox.
EMAILS_PER_RECIPIENT_PER_DAY = 3

Repo = Annotated[ReportRepo | None, Depends(get_report_repo)]
StoreDep = Annotated[Store | None, Depends(get_store)]
Sender = Annotated[EmailSender | None, Depends(get_email_sender)]


def _error(code: int, kind: str, message: str) -> HTTPException:
    return HTTPException(status_code=code, detail={"code": kind, "message": message})


def _storage_off() -> HTTPException:
    return _error(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "storage_unavailable",
        "Saving reports is switched off right now. Your results still work; they just can't be shared.",
    )


def _not_found() -> HTTPException:
    return _error(status.HTTP_404_NOT_FOUND, "report_not_found", "We couldn't find that report.")


def _load(repo: ReportRepo, report_id: str) -> PublicReport | None:
    if not is_report_id(report_id):
        return None  # never query the database with something that can't be an id
    stored = repo.get_report(report_id)
    if stored is None:
        return None
    return public_report(stored, repo.companies_for_report(report_id))


@router.post("/api/reports", status_code=status.HTTP_201_CREATED)
def create_report(workload: Workload, request: Request, repo: Repo, store: StoreDep) -> CreateReportResponse:
    """Run the engine server-side (the client's numbers are never trusted) and save the result."""
    if repo is None or store is None:
        raise _storage_off()
    creator = client_key(request)
    enforce(store, "report", creator, REPORT_LIMITS)
    try:
        report = optimize_workload(workload)
    except EngineInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    report_id = repo.create_report(
        NewReport(
            pricing_version=report.pricing_version,
            tiers_version=report.tiers_version,
            workload=workload.model_dump(mode="json"),
            result=report.model_dump(mode="json"),
            current_monthly=report.totals.current_monthly,
            monthly_savings=report.totals.monthly_savings,
            verdict=report.verdict,
            creator_key=creator,
        )
    )
    return CreateReportResponse(id=report_id, url=f"{public_origin(request)}/r/{report_id}", report=report)


@router.get("/api/reports/{report_id}")
def get_public_report(report_id: str, repo: Repo, response: Response) -> PublicReport:
    if repo is None:
        raise _storage_off()
    found = _load(repo, report_id)
    if found is None:
        raise _not_found()
    response.headers["Cache-Control"] = "no-store"
    return found


@router.get("/r/{report_id}", response_class=HTMLResponse, include_in_schema=False)
def share_page(report_id: str, request: Request, repo: Repo) -> HTMLResponse:
    found = _load(repo, report_id) if repo is not None else None
    page = report_page(request, report_id, found.report if found else None)
    if found is None:
        return HTMLResponse(page, status_code=404, headers={"Cache-Control": "no-store"})
    # Saved reports never change, so crawlers and the CDN can keep the page for an hour.
    return HTMLResponse(page, headers={"Cache-Control": "public, max-age=0, s-maxage=3600"})


@router.get("/og/{report_id}.png", include_in_schema=False)
def og_image(report_id: str, request: Request, repo: Repo) -> Response:
    found = _load(repo, report_id) if repo is not None else None
    if found is None:
        raise _not_found()
    host = public_origin(request).split("://", 1)[-1]
    return Response(
        render_og_image(found.report, host),
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=86400, s-maxage=31536000, immutable"},
    )


def _send(
    sender: EmailSender | None,
    store: Store,
    body: LeadRequest,
    report: WorkloadReport,
    report_url: str,
) -> EmailStatus:
    if sender is None:
        return "not_configured"
    day = utc_day()
    recipient = hashlib.sha256(body.email.encode()).hexdigest()[:24]
    if store.hit(f"email-to:{recipient}:{day}", 86_400) > EMAILS_PER_RECIPIENT_PER_DAY:
        return "limited"
    if store.hit(f"email-all:{day}", 86_400) > get_settings().email_daily_cap:
        return "limited"
    try:
        sender.send(build_email(body.kind, body.email, report, report_url))
    except EmailError as exc:
        log.warning("email to lead failed via %s: %s", sender.name, exc)
        return "failed"
    return "sent"


_DONE = {
    "save_report": "Saved. We've emailed you the link to this report.",
    "meterline_call": "Thanks. Meterline will email you to find a time.",
    "price_alert": "You're on the list. We'll email you when prices drop for your stack.",
}
_STORED = {
    "save_report": "Saved. We couldn't send the email just now, so keep the link below.",
    "meterline_call": "Thanks, your request is in. We couldn't send a confirmation email just now.",
    "price_alert": "You're on the list. We couldn't send a confirmation email just now.",
}


@router.post("/api/leads")
def create_lead(
    body: LeadRequest, request: Request, repo: Repo, store: StoreDep, sender: Sender
) -> LeadResponse:
    if repo is None or store is None:
        raise _storage_off()
    origin = public_origin(request)
    report_url = f"{origin}/r/{body.report_id}"
    if body.website:
        # A bot filled in the hidden field. Look successful, store nothing, send nothing.
        return LeadResponse(email_status="skipped", report_url=report_url, message=_DONE[body.kind])
    key = client_key(request)
    enforce(store, "lead", key, LEAD_LIMITS)
    if not is_report_id(body.report_id):
        raise _not_found()
    stored = repo.get_report(body.report_id)
    if stored is None:
        raise _not_found()
    lead_id = repo.add_lead(
        NewLead(
            report_id=body.report_id,
            kind=body.kind,
            email=body.email,
            company=body.company,
            role=body.role,
            spend_band=body.spend_band,
            client_key=key,
        )
    )
    if lead_id is None:
        # Already asked: don't send a second email for the same request.
        return LeadResponse(
            email_status="skipped",
            duplicate=True,
            report_url=report_url,
            message="You've already done this with that email address, so we haven't sent another email.",
        )
    report = WorkloadReport.model_validate(stored.result)
    email_status = _send(sender, store, body, report, report_url)
    repo.set_email_status(lead_id, email_status)
    message = _DONE[body.kind] if email_status == "sent" else _STORED[body.kind]
    return LeadResponse(email_status=email_status, report_url=report_url, message=message)
