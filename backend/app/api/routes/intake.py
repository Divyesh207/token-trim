"""POST /api/intake: plain-English workload description -> reviewable form lines.

Abuse protection, in the order it runs:
1. Input length: 15-2,000 characters (schema validation, 422 otherwise).
2. Per-IP rate limit: 5 a minute and 30 a day, keyed on a salted hash of the IP (429).
3. Daily spend cap: each call reserves its worst-case cost against LLM_DAILY_CAP_USD before
   calling the model, and settles to the real cost after (503 daily_cap_reached when full).
Every failure returns a JSON {code, message} the frontend uses to fall back to the manual form.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.clients import client_key
from app.core.config import get_settings
from app.core.ratelimit import Limit, enforce
from app.core.store import Store, get_store
from app.engine.catalog import load_catalog
from app.intake.llm import GroqClient, LLMClient
from app.intake.schema import IntakeRequest, IntakeResponse
from app.intake.service import DailyCapReachedError, IntakeError, run_intake

router = APIRouter(tags=["intake"])

INTAKE_LIMITS = (
    Limit("minute", max_hits=5, window_seconds=60),
    Limit("day", max_hits=30, window_seconds=86_400),
)


def get_llm_client() -> LLMClient | None:
    settings = get_settings()
    if not settings.ai_intake_enabled or not settings.groq_api_key or not settings.has_safe_ip_salt:
        return None
    return GroqClient(settings.groq_api_key, system_certs=settings.http_system_certs)


def _unavailable(code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail={"code": code, "message": message}
    )


@router.post("/intake")
def intake(
    body: IntakeRequest,
    request: Request,
    client: Annotated[LLMClient | None, Depends(get_llm_client)],
    store: Annotated[Store | None, Depends(get_store)],
) -> IntakeResponse:
    """Turn a workload description into form lines for the user to review. Never calculates costs."""
    if client is None or store is None:
        raise _unavailable(
            "ai_unavailable", "The plain-English box is switched off right now. Please use the form."
        )
    enforce(store, "intake", client_key(request), INTAKE_LIMITS)
    try:
        return run_intake(
            body.description,
            client=client,
            store=store,
            catalog=load_catalog(),
            daily_cap_usd=get_settings().llm_daily_cap_usd,
        )
    except DailyCapReachedError as exc:
        raise _unavailable(exc.code, exc.message) from exc
    except IntakeError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail={"code": exc.code, "message": exc.message}
        ) from exc
