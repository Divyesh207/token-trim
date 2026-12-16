"""Pure per-request and per-month cost functions. No I/O, no global state.

All prices in the catalogue are USD per 1M tokens.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.engine.catalog import Model, PriceBand

TOKENS_PER_UNIT = 1_000_000
MINUTES_PER_MONTH = 30 * 24 * 60


def cache_hit_rate(requests_per_month: float, ttl_minutes: float) -> float:
    """Share of requests that find the shared prefix still cached.

    Models traffic as a Poisson process spread evenly over a 30-day month: a request is a
    hit if the previous one arrived within the cache lifetime (each hit refreshes the
    entry), so P(hit) = 1 - exp(-rate * ttl). Real traffic is burstier than this, which
    makes the estimate conservative for business-hours workloads.
    """
    if requests_per_month <= 0:
        return 0.0
    rate_per_minute = requests_per_month / MINUTES_PER_MONTH
    return 1.0 - math.exp(-rate_per_minute * ttl_minutes)


@dataclass(frozen=True)
class RequestShape:
    input_tokens: int
    output_tokens: int
    cached_prefix_share: float


def cacheable_tokens(model: Model, band: PriceBand, shape: RequestShape) -> float:
    """Prefix tokens that can be cached, or 0 if the model/band can't cache this prefix."""
    prefix = shape.input_tokens * shape.cached_prefix_share
    if band.cache_read is None or prefix <= 0 or prefix < model.cache_min_tokens:
        return 0.0
    return prefix


def list_request_cost(model: Model, shape: RequestShape) -> float:
    """USD per request at list price, with no caching and no batch discount."""
    band = model.band_for(shape.input_tokens)
    return (shape.input_tokens * band.input + shape.output_tokens * band.output) / TOKENS_PER_UNIT


def cached_request_cost(model: Model, shape: RequestShape, hit_rate: float) -> float:
    """USD per request with prompt caching on the repeated prefix (never worse than no caching)."""
    band = model.band_for(shape.input_tokens)
    prefix = cacheable_tokens(model, band, shape)
    uncached = list_request_cost(model, shape)
    if prefix == 0 or band.cache_read is None:
        return uncached
    write_price = band.cache_write if band.cache_write is not None else band.input
    prefix_price = hit_rate * band.cache_read + (1.0 - hit_rate) * write_price
    cost = (
        (shape.input_tokens - prefix) * band.input + prefix * prefix_price + shape.output_tokens * band.output
    ) / TOKENS_PER_UNIT
    # A team only turns caching on if it helps: with write premiums and few hits it can cost more.
    return min(cost, uncached)


def batch_request_cost(model: Model, shape: RequestShape, hit_rate: float) -> float:
    """USD per deferrable request: the cheaper of batch pricing and the cached synchronous price.

    Where caching does not stack with batch (batch_cache_read is None), a batched request
    pays batch prices on its full input; if caching alone is cheaper, the team would keep
    that request synchronous, so we take the minimum.
    """
    band = model.band_for(shape.input_tokens)
    synchronous = cached_request_cost(model, shape, hit_rate)
    if band.batch_input is None or band.batch_output is None:
        return synchronous
    prefix = cacheable_tokens(model, band, shape)
    if prefix > 0 and band.batch_cache_read is not None:
        if band.batch_cache_write is not None:
            write_price = band.batch_cache_write
        elif band.cache_write is not None:
            write_price = band.cache_write  # undocumented batch write rate: stay conservative
        else:
            write_price = band.batch_input
        prefix_price = hit_rate * band.batch_cache_read + (1.0 - hit_rate) * write_price
        input_cost = (shape.input_tokens - prefix) * band.batch_input + prefix * prefix_price
        batched = (input_cost + shape.output_tokens * band.batch_output) / TOKENS_PER_UNIT
        batched = min(batched, _plain_batch_cost(band, shape))
    else:
        batched = _plain_batch_cost(band, shape)
    return min(batched, synchronous)


def _plain_batch_cost(band: PriceBand, shape: RequestShape) -> float:
    assert band.batch_input is not None and band.batch_output is not None
    return (shape.input_tokens * band.batch_input + shape.output_tokens * band.batch_output) / TOKENS_PER_UNIT


@dataclass(frozen=True)
class SegmentCost:
    """Monthly USD for one model's share of a line's traffic, at each lever stage.

    list_cost: list price, no caching, no batch.
    baseline_cost: what a team pays without doing anything special: list price, plus the
        provider's automatic prompt caching where it has one (OpenAI, Gemini, DeepSeek, Groq
        cache repeated prefixes by default; Anthropic and Mistral need it switched on).
    cached_cost: with prompt caching deliberately used on the repeated prefix.
    final_cost: cached_cost with the deferrable share moved to batch / off-peak pricing.
    All four include the off-peak share of evenly spread traffic for providers with
    time-of-day pricing (DeepSeek).
    """

    list_cost: float
    baseline_cost: float
    cached_cost: float
    final_cost: float
    hit_rate: float


def segment_cost(
    model: Model,
    shape: RequestShape,
    requests: float,
    batchable_share: float,
    *,
    automatic_caching: bool = False,
    offpeak_share: float = 0.0,
) -> SegmentCost:
    """Monthly cost of `requests` requests on `model`, at list, baseline, +caching, +batch.

    offpeak_share is the share of evenly spread synchronous traffic that already falls in a
    provider's discounted hours; that discount is part of every stage, so only moving the
    deferrable share into those hours counts as the batch lever.
    """
    if requests <= 0:
        return SegmentCost(0.0, 0.0, 0.0, 0.0, 0.0)
    hit_rate = cache_hit_rate(requests, model.cache_ttl_minutes)
    band = model.band_for(shape.input_tokens)
    listed = list_request_cost(model, shape)
    cached = cached_request_cost(model, shape, hit_rate)
    batched = batch_request_cost(model, shape, hit_rate)
    if offpeak_share > 0:
        plain_offpeak = _plain_batch_cost(band, shape) if band.has_batch else listed
        listed = (1.0 - offpeak_share) * listed + offpeak_share * min(plain_offpeak, listed)
        cached = (1.0 - offpeak_share) * cached + offpeak_share * batched
    baseline = cached if automatic_caching else listed
    final = (1.0 - batchable_share) * cached + batchable_share * batched
    return SegmentCost(
        list_cost=requests * listed,
        baseline_cost=requests * baseline,
        cached_cost=requests * cached,
        final_cost=requests * final,
        hit_rate=hit_rate,
    )
