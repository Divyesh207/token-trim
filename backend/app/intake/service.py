"""Plain-English intake: spend-capped LLM call, then strict validation and cleaning in code.

The LLM only fills in form fields. Everything it returns is checked against the schema, the
catalogue and the engine's input limits; anything that fails is dropped to null for the user
to fill in, never passed on. Costs are always calculated by the deterministic engine.
"""

from __future__ import annotations

import json
import math
import re

from pydantic import ValidationError

from app.core.store import Store, utc_day
from app.engine.catalog import Catalog
from app.engine.types import (
    MAX_INPUT_TOKENS,
    MAX_OUTPUT_TOKENS,
    MAX_REQUESTS_PER_MONTH,
    QualityRequirement,
    TaskType,
)
from app.intake.llm import (
    INTAKE_MODEL_API_ID,
    INTAKE_MODEL_CATALOG_ID,
    MAX_COMPLETION_TOKENS,
    LLMClient,
    LLMError,
)
from app.intake.prompt import system_prompt, user_message
from app.intake.schema import (
    EXTRACTION_JSON_SCHEMA,
    LINE_FIELDS,
    ExtractedLine,
    Extraction,
    IntakeLine,
    IntakeResponse,
    LineFieldName,
)

MAX_LINES = 20
INVALID_OUTPUT_MESSAGE = (
    "The AI reply didn't match the expected format, so we didn't use it. Please fill in the form instead."
)
#: Conservative token estimate for the reservation: 1 token per 3 characters.
CHARS_PER_TOKEN_ESTIMATE = 3


class IntakeError(Exception):
    """Base class: the caller should fall back to the manual form."""

    code = "ai_failed"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class DailyCapReachedError(IntakeError):
    code = "daily_cap_reached"


class InvalidOutputError(IntakeError):
    code = "ai_invalid_output"


class LLMFailedError(IntakeError):
    code = "ai_failed"


def call_cost_usd(catalog: Catalog, prompt_tokens: int, completion_tokens: int) -> float:
    """List-price cost of one intake call, from the same cited catalogue the engine uses."""
    band = catalog.models[INTAKE_MODEL_CATALOG_ID].band_for(prompt_tokens)
    return (prompt_tokens * band.input + completion_tokens * band.output) / 1_000_000


def worst_case_cost_usd(catalog: Catalog, system: str, user: str) -> float:
    prompt_tokens = math.ceil((len(system) + len(user)) / CHARS_PER_TOKEN_ESTIMATE) + 50
    return call_cost_usd(catalog, prompt_tokens, MAX_COMPLETION_TOKENS)


def run_intake(
    description: str, *, client: LLMClient, store: Store, catalog: Catalog, daily_cap_usd: float
) -> IntakeResponse:
    system = system_prompt(catalog)
    user = user_message(description)
    reserved = worst_case_cost_usd(catalog, system, user)
    day = utc_day()
    if not store.reserve_spend(day, reserved, daily_cap_usd):
        raise DailyCapReachedError(
            "Today's AI budget is used up, so the plain-English box is off until 00:00 UTC. "
            "The form below works exactly the same without it."
        )
    try:
        completion = client.complete(system, user, EXTRACTION_JSON_SCHEMA)
    except LLMError as exc:
        if not exc.may_have_billed:
            store.adjust_spend(day, -reserved)  # nothing was spent: release the reservation
        if exc.kind == "invalid_output":
            raise InvalidOutputError(INVALID_OUTPUT_MESSAGE) from exc
        raise LLMFailedError(f"{exc} Please fill in the form instead.") from exc
    actual = call_cost_usd(catalog, completion.prompt_tokens, completion.completion_tokens)
    if completion.prompt_tokens > 0:
        store.adjust_spend(day, actual - reserved)
    return parse_extraction(completion.content, catalog, description)


def parse_extraction(content: str, catalog: Catalog, description: str = "") -> IntakeResponse:
    """Validate raw LLM output against the schema, then clean each line for the review form."""
    try:
        extraction = Extraction.model_validate(json.loads(content))
    except (ValueError, ValidationError) as exc:
        raise InvalidOutputError(INVALID_OUTPUT_MESSAGE) from exc
    warnings: list[str] = []
    lines = extraction.lines
    if len(lines) > MAX_LINES:
        warnings.append(f"Only the first {MAX_LINES} workloads were kept.")
        lines = lines[:MAX_LINES]
    if not lines:
        warnings.append(
            "We couldn't find an LLM workload in that description. Try naming the model, what it "
            "does and roughly how many calls a month, or fill in the form."
        )
    return IntakeResponse(
        lines=[clean_line(line, catalog, warnings, numbers_in(description), description) for line in lines],
        warnings=warnings,
        llm_model=INTAKE_MODEL_API_ID,
    )


_NUMBER_LIMITS: dict[LineFieldName, int] = {
    "requests_per_month": MAX_REQUESTS_PER_MONTH,
    "avg_input_tokens": MAX_INPUT_TOKENS,
    "avg_output_tokens": MAX_OUTPUT_TOKENS,
}


_NUMBER = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(%|(?:k|m|b|thousand|million|billion)\b)?", re.IGNORECASE)
_SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6, "b": 1e9, "billion": 1e9, "%": 0.01}


def numbers_in(text: str) -> set[float]:
    """Every number written in the text, with k/M/B and % suffixes applied ("40k" -> 40000)."""
    found: set[float] = set()
    for digits, suffix in _NUMBER.findall(text):
        try:
            value = float(digits.replace(",", ""))
        except ValueError:
            continue
        found.add(value * _SCALE.get(suffix.lower(), 1.0) if suffix else value)
    return found


def _written(value: float, numbers: set[float]) -> bool:
    return any(math.isclose(value, n, rel_tol=1e-9, abs_tol=1e-9) for n in numbers)


def clean_line(
    line: ExtractedLine,
    catalog: Catalog,
    warnings: list[str],
    written: set[float] | None = None,
    description: str = "",
) -> IntakeLine:
    label = line.label.strip()[:80] or None
    name = label or "a workload"
    stated: set[str] = {name for name in line.stated if name in LINE_FIELDS}
    # Don't take the model's word for "stated": a number counts only if the user wrote it, and a
    # model only if what they wrote is in the text. Converted or estimated values stay marked.
    if written is not None:
        for field in (*LINE_FIELDS[1:4], *LINE_FIELDS[6:]):  # the five numeric fields
            claimed: float | None = getattr(line, field)
            if field in stated and (claimed is None or not _written(claimed, written)):
                stated.discard(field)
        mention = (line.model_mentioned or "").strip().lower()
        if "model_id" in stated and (not mention or mention not in description.lower()):
            stated.discard("model_id")
    missing: list[LineFieldName] = []
    dropped: set[LineFieldName] = set()

    model_id = line.model_id
    if model_id is not None and model_id not in catalog.models:
        mention = line.model_mentioned or model_id
        warnings.append(
            f"We couldn't match '{mention}' to a model in our catalogue for {name}; please pick one."
        )
        model_id = None
        dropped.add("model_id")
    if model_id is None:
        missing.append("model_id")

    numbers: dict[LineFieldName, int | None] = {}
    number_fields: tuple[LineFieldName, ...] = ("requests_per_month", "avg_input_tokens", "avg_output_tokens")
    for field in number_fields:
        value: int | None = getattr(line, field)
        if value is not None and not 1 <= value <= _NUMBER_LIMITS[field]:
            value = None
            dropped.add(field)
        if value is None:
            missing.append(field)
        numbers[field] = value

    shares: dict[LineFieldName, float] = {}
    share_fields: tuple[LineFieldName, ...] = ("cached_prefix_share", "batchable_share")
    for field in share_fields:
        raw: float | None = getattr(line, field)
        if raw is None or math.isnan(raw) or not 0.0 <= raw <= 1.0:
            if raw is not None:
                dropped.add(field)
            shares[field] = 0.0
            stated.discard(field)  # a default we chose is never "stated"
        else:
            shares[field] = round(raw, 2)

    if dropped:
        warnings.append(
            f"Some values the AI suggested for {name} were outside what we accept, so we left them for you."
        )

    task_type = line.task_type or TaskType.CHAT
    quality = line.quality or QualityRequirement.GOOD_ENOUGH
    if line.task_type is None:
        stated.discard("task_type")
    if line.quality is None:
        stated.discard("quality")

    inferred = [f for f in LINE_FIELDS if f not in stated and f not in missing]
    return IntakeLine(
        label=label,
        model_mentioned=line.model_mentioned,
        model_id=model_id,
        requests_per_month=numbers["requests_per_month"],
        avg_input_tokens=numbers["avg_input_tokens"],
        avg_output_tokens=numbers["avg_output_tokens"],
        task_type=task_type,
        quality=quality,
        cached_prefix_share=shares["cached_prefix_share"],
        batchable_share=shares["batchable_share"],
        inferred=inferred,
        missing=missing,
        note=line.note.strip()[:300] if line.note else None,
    )
