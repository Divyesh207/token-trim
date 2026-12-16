"""Loads and validates the versioned pricing catalogue and model tiers (app/data/*.json)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.engine.types import TaskType

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class PriceBand(BaseModel):
    """Prices (USD per 1M tokens) for prompts up to max_prompt_tokens (None = no upper bound)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    max_prompt_tokens: int | None
    input: float = Field(ge=0)
    output: float = Field(ge=0)
    cache_read: float | None = Field(default=None, ge=0)
    cache_write: float | None = Field(default=None, ge=0)
    batch_input: float | None = Field(default=None, ge=0)
    batch_output: float | None = Field(default=None, ge=0)
    batch_cache_read: float | None = Field(default=None, ge=0)
    batch_cache_write: float | None = Field(default=None, ge=0)

    @property
    def has_batch(self) -> bool:
        return self.batch_input is not None and self.batch_output is not None


class Provider(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    name: str
    pricing_url: str
    caching_url: str
    batch_url: str
    automatic_caching: bool
    batch_label: str
    checked: str
    #: Hours per week billed at the full rate, for providers with off-peak pricing (DeepSeek).
    peak_hours_per_week: float | None = Field(default=None, ge=0, le=168)

    @property
    def offpeak_share(self) -> float:
        """Share of evenly spread traffic that falls outside peak hours (0 without off-peak pricing)."""
        if self.peak_hours_per_week is None:
            return 0.0
        return 1.0 - self.peak_hours_per_week / 168.0


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    provider: str
    name: str
    api_id: str
    tier_label: Literal["flagship", "mid", "small"]
    status: Literal["current", "legacy", "preview"]
    context_window: int | None
    max_output: int | None
    cache_ttl_minutes: float = Field(gt=0)
    cache_min_tokens: int = Field(ge=0)
    bands: tuple[PriceBand, ...] = Field(min_length=1)
    price_note: str | None
    #: Announced price change already used in the prices above; shown as a warning on current spend.
    price_change_note: str | None = None

    @model_validator(mode="after")
    def _bands_sorted_with_open_last(self) -> Model:
        limits = [b.max_prompt_tokens for b in self.bands]
        if limits[-1] is not None:
            raise ValueError(f"{self.id}: last price band must be open-ended")
        bounded = [limit for limit in limits[:-1] if limit is not None]
        if len(bounded) != len(limits) - 1 or bounded != sorted(bounded):
            raise ValueError(f"{self.id}: price bands must be ascending with one open band last")
        return self

    def band_for(self, prompt_tokens: int) -> PriceBand:
        """Price band for a request with this many input tokens (cached tokens included)."""
        for band in self.bands:
            if band.max_prompt_tokens is None or prompt_tokens <= band.max_prompt_tokens:
                return band
        return self.bands[-1]

    def fits(self, input_tokens: int, output_tokens: int) -> bool:
        """True if the request fits the model's context and output limits (unknown limits pass)."""
        if self.context_window is not None and input_tokens + output_tokens > self.context_window:
            return False
        return self.max_output is None or output_tokens <= self.max_output


class TierEntry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    evidence: dict[str, float | str]
    tiers: dict[TaskType, int]


class Catalog(BaseModel):
    model_config = ConfigDict(frozen=True)

    pricing_version: str
    tiers_version: str
    providers: dict[str, Provider]
    models: dict[str, Model]
    tiers: dict[str, TierEntry]
    evidence_sources: dict[str, dict[str, str]]

    def tier(self, model_id: str, task: TaskType) -> int | None:
        entry = self.tiers.get(model_id)
        return None if entry is None else entry.tiers.get(task)

    def is_recommendable(self, model_id: str) -> bool:
        """Only current models with a known context window and a sourced tier are ever recommended."""
        model = self.models[model_id]
        return model.status == "current" and model.context_window is not None and model_id in self.tiers


def build_catalog(pricing: dict[str, object], tiers: dict[str, object]) -> Catalog:
    providers = [Provider.model_validate(p) for p in _as_list(pricing["providers"])]
    models = [Model.model_validate(m) for m in _as_list(pricing["models"])]
    tier_models = _as_dict(tiers["models"])
    catalog = Catalog(
        pricing_version=str(pricing["version"]),
        tiers_version=str(tiers["version"]),
        providers={p.id: p for p in providers},
        models={m.id: m for m in models},
        tiers={k: TierEntry.model_validate(v) for k, v in tier_models.items()},
        evidence_sources={k: dict(_as_dict(v)) for k, v in _as_dict(tiers["evidence_sources"]).items()},
    )
    _check_integrity(catalog, len(models))
    return catalog


def _check_integrity(catalog: Catalog, model_count: int) -> None:
    if len(catalog.models) != model_count:
        raise ValueError("duplicate model ids in pricing catalogue")
    for model in catalog.models.values():
        if model.provider not in catalog.providers:
            raise ValueError(f"{model.id}: unknown provider {model.provider}")
    for model_id, entry in catalog.tiers.items():
        if model_id not in catalog.models:
            raise ValueError(f"tiers.json references unknown model {model_id}")
        if any(t not in (1, 2, 3) for t in entry.tiers.values()):
            raise ValueError(f"{model_id}: tiers must be 1, 2 or 3")


def _as_list(value: object) -> list[object]:
    if not isinstance(value, list):
        raise TypeError("expected a JSON array")
    return value


def _as_dict(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError("expected a JSON object")
    return value


@lru_cache
def load_catalog() -> Catalog:
    pricing = json.loads((DATA_DIR / "pricing.json").read_text(encoding="utf-8"))
    tiers = json.loads((DATA_DIR / "tiers.json").read_text(encoding="utf-8"))
    return build_catalog(pricing, tiers)
