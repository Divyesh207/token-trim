"""Unit tests for the pure per-request cost functions."""

import math

import pytest

from app.engine.catalog import Catalog
from app.engine.costing import (
    RequestShape,
    batch_request_cost,
    cache_hit_rate,
    cached_request_cost,
    list_request_cost,
    segment_cost,
)


def test_list_cost_is_tokens_times_price_per_million(catalog: Catalog) -> None:
    shape = RequestShape(input_tokens=1_000, output_tokens=200, cached_prefix_share=0.0)
    # (1,000 x $10 + 200 x $30) / 1M = $0.016 per request
    assert list_request_cost(catalog.models["big"], shape) == pytest.approx(0.016)


def test_long_prompt_uses_the_higher_price_band(catalog: Catalog) -> None:
    banded = catalog.models["banded"]
    short = RequestShape(100_000, 1_000, 0.0)
    long = RequestShape(100_001, 1_000, 0.0)
    assert list_request_cost(banded, short) == pytest.approx((100_000 * 1.0 + 1_000 * 2.0) / 1e6)
    assert list_request_cost(banded, long) == pytest.approx((100_001 * 2.0 + 1_000 * 4.0) / 1e6)


def test_cache_hit_rate_follows_poisson_arrivals() -> None:
    # 43,200 requests in a 30-day month = 1 per minute; with a 5-minute TTL, P(hit) = 1 - e^-5.
    assert cache_hit_rate(43_200, 5) == pytest.approx(1 - math.exp(-5))
    assert cache_hit_rate(0, 5) == 0.0
    assert cache_hit_rate(10, 5) < 0.01  # a handful of requests a month almost never hit


def test_caching_discounts_only_the_repeated_prefix(catalog: Catalog) -> None:
    big = catalog.models["big"]
    shape = RequestShape(input_tokens=10_000, output_tokens=500, cached_prefix_share=0.6)
    hit = 0.9
    prefix = 6_000
    expected = (4_000 * 10.0 + prefix * (hit * 1.0 + (1 - hit) * 12.5) + 500 * 30.0) / 1e6
    assert cached_request_cost(big, shape, hit) == pytest.approx(expected)


def test_prefix_below_provider_minimum_is_not_cached(catalog: Catalog) -> None:
    big = catalog.models["big"]  # minimum 1,024 tokens
    shape = RequestShape(input_tokens=2_000, output_tokens=100, cached_prefix_share=0.5)  # 1,000-token prefix
    assert cached_request_cost(big, shape, hit_rate=1.0) == list_request_cost(big, shape)


def test_caching_never_costs_more_than_not_caching(catalog: Catalog) -> None:
    # With a 25% write premium and almost no hits, caching would cost more; the engine declines it.
    big = catalog.models["big"]
    shape = RequestShape(10_000, 100, 0.9)
    assert cached_request_cost(big, shape, hit_rate=0.01) == pytest.approx(list_request_cost(big, shape))


def test_batch_stacks_with_caching_only_where_documented(catalog: Catalog) -> None:
    shape = RequestShape(input_tokens=10_000, output_tokens=500, cached_prefix_share=0.8)
    hit = 1.0
    # big: batch cache read $0.50 applies to the prefix.
    big = catalog.models["big"]
    assert batch_request_cost(big, shape, hit) == pytest.approx(
        (2_000 * 5.0 + 8_000 * 0.5 + 500 * 15.0) / 1e6
    )
    # mid: no stacking, so a batched request pays batch input on everything,
    # unless synchronous caching is cheaper, in which case the request stays synchronous.
    mid = catalog.models["mid"]
    plain_batch = (10_000 * 1.0 + 500 * 3.0) / 1e6
    cached_sync = (2_000 * 2.0 + 8_000 * 0.2 + 500 * 6.0) / 1e6
    assert batch_request_cost(mid, shape, hit) == pytest.approx(min(plain_batch, cached_sync))


def test_segment_stages_are_monotonic(catalog: Catalog) -> None:
    shape = RequestShape(8_000, 400, 0.7)
    seg = segment_cost(catalog.models["big"], shape, requests=200_000, batchable_share=0.5)
    assert seg.list_cost >= seg.cached_cost >= seg.final_cost > 0
