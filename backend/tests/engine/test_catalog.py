"""Integrity checks on the real, source-cited pricing catalogue and tiers."""

import copy
from datetime import date

import pytest

from app.engine.catalog import build_catalog, load_catalog
from tests.engine.conftest import SYNTHETIC_PRICING, SYNTHETIC_TIERS

REQUIRED_PROVIDERS = {"openai", "anthropic", "google", "mistral", "deepseek", "groq"}


def test_catalogue_covers_the_six_required_providers_with_three_sizes() -> None:
    catalog = load_catalog()
    assert set(catalog.providers) == REQUIRED_PROVIDERS
    for provider in REQUIRED_PROVIDERS:
        labels = {m.tier_label for m in catalog.models.values() if m.provider == provider}
        assert "flagship" in labels and "small" in labels, provider


def test_every_provider_cites_official_https_sources_checked_this_week() -> None:
    for provider in load_catalog().providers.values():
        for url in (provider.pricing_url, provider.caching_url, provider.batch_url):
            assert url.startswith("https://")
        assert date.fromisoformat(provider.checked) >= date(2026, 12, 15)


def test_prices_are_internally_consistent() -> None:
    for model in load_catalog().models.values():
        for band in model.bands:
            assert band.input > 0 and band.output > 0, model.id
            if band.cache_read is not None:
                assert band.cache_read < band.input, model.id
            if band.batch_input is not None and band.batch_output is not None:
                assert band.batch_input <= band.input and band.batch_output <= band.output, model.id


def test_recommendable_models_have_tiers_context_and_evidence() -> None:
    catalog = load_catalog()
    for model_id in catalog.models:
        if catalog.is_recommendable(model_id):
            entry = catalog.tiers[model_id]
            assert entry.tiers and entry.evidence, model_id
            assert set(entry.evidence) <= set(catalog.evidence_sources), model_id
    assert not catalog.is_recommendable("qwen3.8-27b")  # preview
    assert not catalog.is_recommendable("gpt-4o")  # legacy


def test_unsorted_price_bands_are_rejected() -> None:
    pricing = copy.deepcopy(SYNTHETIC_PRICING)
    pricing["models"][4]["bands"].reverse()  # open band first
    with pytest.raises(ValueError, match="price band"):
        build_catalog(pricing, SYNTHETIC_TIERS)
