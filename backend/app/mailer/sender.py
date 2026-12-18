"""Transactional email behind a small interface, so the provider can change without touching routes.

To add a provider, write a class with `name` and `send(message)` that raises EmailError on
failure, and return it from `get_email_sender`. Two are wired up:

- SmtpSender (the default): any SMTP server. In production it's a Gmail account with an app
  password, because every API provider the brief names (Resend, Postmark, SES) only delivers to
  your own address until you verify a domain you own, and the project has no paid domain.
- ResendSender: for when a domain is verified. Switching is one environment variable.
"""

from __future__ import annotations

import smtplib
import ssl
from collections.abc import Callable
from dataclasses import dataclass
from email.message import EmailMessage as MimeMessage
from email.utils import formataddr, parseaddr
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


SmtpFactory = Callable[[str, int, float, ssl.SSLContext], smtplib.SMTP]


def _default_smtp(host: str, port: int, timeout: float, context: ssl.SSLContext) -> smtplib.SMTP:
    if port == 465:
        return smtplib.SMTP_SSL(host, port, timeout=timeout, context=context)
    smtp = smtplib.SMTP(host, port, timeout=timeout)
    smtp.starttls(context=context)
    return smtp


class SmtpSender:
    """Plain SMTP with TLS: Gmail (app password), Outlook, Zoho, Brevo's relay or any other server."""

    name = "smtp"

    def __init__(
        self,
        host: str,
        port: int,
        username: str,
        password: str,
        sender: str | None = None,
        *,
        connect: SmtpFactory = _default_smtp,
    ) -> None:
        self._host, self._port = host, port
        self._username, self._password = username, password
        self._from = sender or formataddr(("TokenTrim", username))
        self._context = ssl.create_default_context()  # verifies the server certificate and host name
        self._connect = connect

    def send(self, message: EmailMessage) -> None:
        mime = MimeMessage()
        mime["From"] = self._from
        mime["To"] = message.to
        mime["Subject"] = message.subject
        mime["Reply-To"] = parseaddr(self._from)[1]
        mime.set_content(message.text)
        mime.add_alternative(message.html, subtype="html")
        try:
            with self._connect(self._host, self._port, 8.0, self._context) as smtp:
                smtp.login(self._username, self._password)
                refused = smtp.send_message(mime)
        except smtplib.SMTPAuthenticationError as exc:
            raise EmailError(
                "SMTP login was refused (check the username and app password)", exc.smtp_code
            ) from exc
        except smtplib.SMTPException as exc:
            code = getattr(exc, "smtp_code", None)
            raise EmailError(f"SMTP server rejected the email: {type(exc).__name__}", code) from exc
        except OSError as exc:  # DNS, refused connection, timeout, TLS failure
            raise EmailError(f"could not reach the SMTP server: {type(exc).__name__}") from exc
        if refused:
            raise EmailError("SMTP server refused the recipient")


def get_email_sender() -> EmailSender | None:
    """The configured sender, or None when email is switched off or has no key (leads still stored)."""
    settings = get_settings()
    provider = settings.email_provider.strip().lower()
    if provider == "smtp" and settings.smtp_username and settings.smtp_password:
        return SmtpSender(
            settings.smtp_host,
            settings.smtp_port,
            settings.smtp_username,
            # Gmail shows app passwords as four groups of four letters; spaces are not part of it.
            settings.smtp_password.replace(" ", ""),
            settings.email_from or None,
        )
    if provider == "resend" and settings.resend_api_key:
        return ResendSender(
            settings.resend_api_key,
            settings.email_from or "TokenTrim <onboarding@resend.dev>",
            system_certs=settings.http_system_certs,
        )
    return None
