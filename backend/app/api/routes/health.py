from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app import __version__
from app.core.config import get_settings
from app.mailer.sender import get_email_sender

router = APIRouter(tags=["health"])


class ConfigPresence(BaseModel):
    """Which settings are present. Booleans only: no value, length or prefix is ever exposed."""

    production: bool
    database: bool
    groq_key: bool
    ip_salt_set: bool
    ai_intake_enabled: bool
    email: bool


class HealthResponse(BaseModel):
    status: Literal["ok"]
    version: str
    config: ConfigPresence


@router.get("/health")
def health() -> HealthResponse:
    """Liveness check, plus which optional services are configured (for deploy checks)."""
    s = get_settings()
    return HealthResponse(
        status="ok",
        version=__version__,
        config=ConfigPresence(
            production=s.is_production,
            database=bool(s.database_url),
            groq_key=bool(s.groq_api_key),
            ip_salt_set=not s.ip_salt_is_placeholder,
            ai_intake_enabled=s.ai_intake_enabled,
            email=get_email_sender() is not None,
        ),
    )
