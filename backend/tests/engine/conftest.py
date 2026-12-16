"""A small synthetic catalogue with round numbers, so engine maths can be checked by hand."""

import copy
from collections.abc import Callable
from typing import Any

import pytest

from app.engine.catalog import Catalog, build_catalog
from app.engine.types import WorkloadLine

ALL_TASKS = ["chat", "classification", "summarization", "code_generation", "rag_qa", "agentic"]


def _band(**prices: float | int | None) -> dict[str, Any]:
    base: dict[str, Any] = {
        "max_prompt_tokens": None,
        "cache_read": None,
        "cache_write": None,
        "batch_input": None,
        "batch_output": None,
        "batch_cache_read": None,
        "batch_cache_write": None,
    }
    base.update(prices)
    return base


def _model(model_id: str, provider: str, bands: list[dict[str, Any]], **extra: Any) -> dict[str, Any]:
    model = {
        "id": model_id,
        "provider": provider,
        "name": model_id.title(),
        "api_id": model_id,
        "tier_label": "mid",
        "status": "current",
        "context_window": 200_000,
        "max_output": None,
        "cache_ttl_minutes": 5,
        "cache_min_tokens": 1024,
        "bands": bands,
        "price_note": None,
    }
    model.update(extra)
    return model


def _provider(pid: str) -> dict[str, Any]:
    return {
        "id": pid,
        "name": pid.upper(),
        "pricing_url": f"https://{pid}.example/pricing",
        "caching_url": f"https://{pid}.example/caching",
        "batch_url": f"https://{pid}.example/batch",
        "automatic_caching": False,
        "batch_label": "Batch API",
        "checked": "2026-12-16",
    }


SYNTHETIC_PRICING: dict[str, Any] = {
    "version": "test",
    "providers": [_provider("p"), _provider("q")],
    "models": [
        # Frontier model with cache-write premium; caching stacks with batch.
        _model(
            "big",
            "p",
            [
                _band(
                    input=10.0,
                    output=30.0,
                    cache_read=1.0,
                    cache_write=12.5,
                    batch_input=5.0,
                    batch_output=15.0,
                    batch_cache_read=0.5,
                    batch_cache_write=6.25,
                )
            ],
            tier_label="flagship",
        ),
        # Mid model: no write premium; batch does NOT stack with caching.
        _model(
            "mid",
            "p",
            [_band(input=2.0, output=6.0, cache_read=0.2, batch_input=1.0, batch_output=3.0)],
        ),
        # Tiny model with a small context window.
        _model(
            "tiny",
            "q",
            [
                _band(
                    input=0.1,
                    output=0.4,
                    cache_read=0.01,
                    batch_input=0.05,
                    batch_output=0.2,
                    batch_cache_read=0.005,
                )
            ],
            tier_label="small",
            context_window=32_000,
        ),
        # Older model users may be on; never recommended (no tier).
        _model("legacy", "p", [_band(input=20.0, output=60.0)], status="legacy", context_window=None),
        # Two price bands by prompt length.
        _model(
            "banded",
            "q",
            [
                _band(max_prompt_tokens=100_000, input=1.0, output=2.0),
                _band(input=2.0, output=4.0),
            ],
        ),
    ],
}

SYNTHETIC_TIERS: dict[str, Any] = {
    "version": "test",
    "evidence_sources": {"x": {"name": "test", "url": "https://x.example", "checked": "2026-12-16"}},
    "models": {
        "big": {"evidence": {"x": 1}, "tiers": dict.fromkeys(ALL_TASKS, 1)},
        "mid": {"evidence": {"x": 1}, "tiers": dict.fromkeys(ALL_TASKS, 2)},
        "tiny": {"evidence": {"x": 1}, "tiers": dict.fromkeys(ALL_TASKS[:-1], 3)},
        "banded": {"evidence": {"x": 1}, "tiers": {"chat": 2}},
    },
}


@pytest.fixture
def catalog() -> Catalog:
    return build_catalog(SYNTHETIC_PRICING, SYNTHETIC_TIERS)


def catalog_with_provider(provider_id: str, **overrides: Any) -> Catalog:
    """The synthetic catalogue with one provider's fields changed (e.g. automatic caching)."""
    pricing = copy.deepcopy(SYNTHETIC_PRICING)
    for provider in pricing["providers"]:
        if provider["id"] == provider_id:
            provider.update(overrides)
    return build_catalog(pricing, SYNTHETIC_TIERS)


LineFactory = Callable[..., WorkloadLine]


@pytest.fixture
def make_line() -> LineFactory:
    def factory(**overrides: Any) -> WorkloadLine:
        data: dict[str, Any] = {
            "model_id": "big",
            "requests_per_month": 100_000,
            "avg_input_tokens": 2_000,
            "avg_output_tokens": 500,
            "task_type": "chat",
            "quality": "good_enough",
            "cached_prefix_share": 0.0,
            "batchable_share": 0.0,
        }
        data.update(overrides)
        return WorkloadLine.model_validate(data)

    return factory
