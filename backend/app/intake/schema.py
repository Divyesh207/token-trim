"""What the LLM must return (validated in code), and what the API returns after cleaning it."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.engine.types import QualityRequirement, TaskType

LineFieldName = Literal[
    "model_id",
    "requests_per_month",
    "avg_input_tokens",
    "avg_output_tokens",
    "task_type",
    "quality",
    "cached_prefix_share",
    "batchable_share",
]
LINE_FIELDS: tuple[LineFieldName, ...] = (
    "model_id",
    "requests_per_month",
    "avg_input_tokens",
    "avg_output_tokens",
    "task_type",
    "quality",
    "cached_prefix_share",
    "batchable_share",
)

MAX_DESCRIPTION_CHARS = 2_000
MIN_DESCRIPTION_CHARS = 15


class ExtractedLine(BaseModel):
    """One workload line exactly as the LLM produced it. Nothing here is trusted yet."""

    model_config = ConfigDict(extra="forbid")

    label: str
    model_mentioned: str | None
    model_id: str | None
    requests_per_month: int | None
    avg_input_tokens: int | None
    avg_output_tokens: int | None
    task_type: TaskType | None
    quality: QualityRequirement | None
    cached_prefix_share: float | None
    batchable_share: float | None
    #: Free strings on purpose: names that aren't line fields are dropped in code, not fatal.
    stated: list[str]
    note: str | None


class Extraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    lines: list[ExtractedLine]


def _nullable(kind: str | dict[str, Any]) -> dict[str, Any]:
    if isinstance(kind, dict):
        return {"anyOf": [kind, {"type": "null"}]}
    return {"type": [kind, "null"]}


#: JSON schema sent to the model (strict structured output). Kept by hand rather than
#: generated, so it uses only the subset of JSON Schema that strict mode accepts.
EXTRACTION_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["lines"],
    "properties": {
        "lines": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "label",
                    "model_mentioned",
                    "model_id",
                    *LINE_FIELDS[1:],
                    "stated",
                    "note",
                ],
                "properties": {
                    "label": {"type": "string"},
                    "model_mentioned": _nullable("string"),
                    "model_id": _nullable("string"),
                    "requests_per_month": _nullable("integer"),
                    "avg_input_tokens": _nullable("integer"),
                    "avg_output_tokens": _nullable("integer"),
                    "task_type": _nullable({"type": "string", "enum": [t.value for t in TaskType]}),
                    "quality": _nullable({"type": "string", "enum": [q.value for q in QualityRequirement]}),
                    "cached_prefix_share": _nullable("number"),
                    "batchable_share": _nullable("number"),
                    "stated": {"type": "array", "items": {"type": "string"}},
                    "note": _nullable("string"),
                },
            },
        }
    },
}


class IntakeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str = Field(min_length=MIN_DESCRIPTION_CHARS, max_length=MAX_DESCRIPTION_CHARS)


class IntakeLine(BaseModel):
    """A cleaned line for the review form. Null numbers must be filled in by the user."""

    label: str | None
    model_mentioned: str | None
    model_id: str | None
    requests_per_month: int | None
    avg_input_tokens: int | None
    avg_output_tokens: int | None
    task_type: TaskType
    quality: QualityRequirement
    cached_prefix_share: float
    batchable_share: float
    inferred: list[LineFieldName] = Field(
        description="Fields the AI estimated rather than read from the text"
    )
    missing: list[LineFieldName] = Field(description="Fields left empty for the user to fill in")
    note: str | None


class IntakeResponse(BaseModel):
    lines: list[IntakeLine]
    warnings: list[str]
    llm_model: str
