"""Transactional email behind a small interface, so the provider can change without touching routes.

To add a provider, write a class with `name` and `send(message)` that raises EmailError on
failure, and return it from `get_email_sender`. Resend is the one wired up (the brief names
Resend, Postmark and SES; Resend's free tier needs no card and has the simplest API).
"""

from __future__ import annotations

import ssl
from dataclasses import dataclass
from typing import Protocol

import httpx

from app.core.config import get_settings

RESEND_URL = "https://api.resend.com/emails"


@dataclass(frozen=True)
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str


class EmailError(Exception):
    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


class EmailSender(Protocol):
    name: str

    def send(self, message: EmailMessage) -> None:
        """Hand the message to the provider. Raises EmailError if it was not accepted."""


class ResendSender:
    name = "resend"

    def __init__(
        self,
        api_key: str,
        sender: str,
        *,
        system_certs: bool = False,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._api_key = api_key
        self._from = sender
        verify: ssl.SSLContext | bool = ssl.create_default_context() if system_certs else True
        self._client = httpx.Client(timeout=8, verify=verify, transport=transport)

    def send(self, message: EmailMessage) -> None:
        try:
            res = self._client.post(
                RESEND_URL,
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={
                    "from": self._from,
                    "to": [message.to],
                    "subject": message.subject,
                    "text": message.text,
                    "html": message.html,
                },
            )
        except httpx.HTTPError as exc:
            raise EmailError(f"could not reach Resend: {type(exc).__name__}") from exc
        if res.status_code >= 400:
            # Resend explains rejections in {"message": ...}; it never echoes the API key.
            try:
                detail = str(res.json().get("message", ""))[:200]
            except ValueError:
                detail = ""
            raise EmailError(f"Resend rejected the email ({res.status_code}): {detail}", res.status_code)


def get_email_sender() -> EmailSender | None:
    """The configured sender, or None when email is switched off or has no key (leads still stored)."""
    settings = get_settings()
    provider = settings.email_provider.strip().lower()
    if provider == "resend" and settings.resend_api_key:
        return ResendSender(
            settings.resend_api_key, settings.email_from, system_certs=settings.http_system_certs
        )
    return None
