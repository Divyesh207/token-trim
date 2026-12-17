"""The three transactional emails: report link, Meterline call request, price-drop alert signup.

Plain text plus a simple HTML version. Every value is escaped; nothing the visitor typed other
than their own company name appears in the email, and only in the Meterline confirmation.
"""

from __future__ import annotations

import html

from app.engine.types import WorkloadReport
from app.mailer.sender import EmailMessage
from app.reports.og import usd
from app.reports.repo import LeadKind


def _summary(report: WorkloadReport) -> str:
    t = report.totals
    if report.verdict == "efficient":
        return (
            f"Your stack costs about {usd(t.current_monthly)} a month and is already close to the "
            "cheapest setup."
        )
    return (
        f"Your stack costs about {usd(t.current_monthly)} a month. With the changes in the report it would "
        f"cost {usd(t.optimized_monthly)}: {usd(t.monthly_savings)} a month, {usd(t.annual_savings)} a year."
    )


def build_email(kind: LeadKind, to: str, report: WorkloadReport, report_url: str) -> EmailMessage:
    summary = _summary(report)
    if kind == "meterline_call":
        subject = "Your Meterline call request"
        intro = (
            "Thanks for asking about Meterline committed capacity. Your request and your report are with "
            "the Meterline team, who will reply to this address to find a time."
        )
    elif kind == "price_alert":
        subject = "You're on the TokenTrim price-drop list"
        intro = (
            "You asked to hear when prices drop for the models in your report. We'll email you if a "
            "provider's price change would save you money. You can reply 'stop' at any time."
        )
    else:
        subject = f"Your TokenTrim report: {usd(report.totals.monthly_savings)}/month to save"
        intro = (
            "Here is the link to your LLM cost report. It shows every price we used and where it came from."
        )

    footer = (
        "You're getting this because this address was entered on TokenTrim. "
        "If that wasn't you, you can ignore it."
    )
    text = f"{intro}\n\n{summary}\n\nYour report: {report_url}\n\n--\nTokenTrim by Meterline\n{footer}\n"
    e = html.escape
    body = f"""<!doctype html>
<html lang="en"><body
 style="margin:0;background:#f8fafc;font-family:Arial,Helvetica,sans-serif;color:#0f172a">
<div style="max-width:560px;margin:0 auto;padding:32px 24px">
<p style="font-size:18px;font-weight:bold;margin:0 0 24px">TokenTrim</p>
<p style="font-size:16px;line-height:1.5">{e(intro)}</p>
<p style="font-size:16px;line-height:1.5">{e(summary)}</p>
<p style="margin:28px 0"><a href="{e(report_url, quote=True)}"
 style="background:#047857;color:#ffffff;padding:12px 20px;border-radius:8px;
 text-decoration:none;font-weight:bold">
Open your report</a></p>
<p style="font-size:13px;color:#475569;line-height:1.5">{e(footer)}</p>
</div></body></html>"""
    return EmailMessage(to=to, subject=subject, text=text, html=body)
