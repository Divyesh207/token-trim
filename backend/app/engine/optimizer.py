"""Deterministic optimizer: turns workload lines into recommendations and lever savings.

Lever order (each lever is priced on the result of the previous one, so nothing is
counted twice and the lever savings sum exactly to current - optimised):

1. Model choice: either DOWNGRADE (move all traffic to a cheaper model that meets the
   quality requirement) or ROUTING (keep the current model, send an assumed share of
   easy requests to a small model). They are alternatives, never both, because routing
   from a model we just told you to leave would count the same requests twice.
2. CACHING on the chosen model(s), at *their* cache prices, never the old model's.
3. BATCH on the deferrable share, after caching, because batch and caching stack on some
   providers and not on others (see costing.batch_request_cost).
4. Meterline COMMITTED CAPACITY: a flat 20% off whatever spend is left, reported
   separately from the self-serve levers.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.engine.assumptions import (
    COMMITMENT_DISCOUNT,
    EFFICIENT_THRESHOLD_USD,
    METERLINE_THRESHOLD_USD,
    ROUTING_SHARE,
    ROUTING_SHARE_REASON,
)
from app.engine.catalog import Catalog, Model, load_catalog
from app.engine.costing import RequestShape, list_request_cost, segment_cost
from app.engine.types import (
    MAX_TIER,
    REQUIREMENT_LABELS,
    TASK_LABELS,
    Action,
    LeverSavings,
    LineResult,
    ModelOption,
    Verdict,
    Workload,
    WorkloadLine,
    WorkloadReport,
    WorkloadTotals,
)

LEVER_ORDER = [
    "1. Model choice: downgrade OR routing (never both on the same requests)",
    "2. Prompt caching on the chosen model's cache prices",
    "3. Batch / deferred pricing on the share that can wait",
    "4. Meterline committed capacity: 20% off the remaining spend (shown separately)",
]


class EngineInputError(ValueError):
    """Input that passes schema validation but is impossible for the catalogue."""


@dataclass(frozen=True)
class Plan:
    action: Action
    segments: tuple[tuple[Model, float], ...]  # (model, share of requests)


@dataclass(frozen=True)
class PlanCost:
    list_cost: float
    cached_cost: float
    final_cost: float
    hit_rates: dict[str, float]


def evaluate_plan(plan: Plan, line: WorkloadLine) -> PlanCost:
    shape = _shape(line)
    totals = [0.0, 0.0, 0.0]
    hit_rates: dict[str, float] = {}
    for model, share in plan.segments:
        seg = segment_cost(model, shape, line.requests_per_month * share, line.batchable_share)
        totals[0] += seg.list_cost
        totals[1] += seg.cached_cost
        totals[2] += seg.final_cost
        hit_rates[model.id] = seg.hit_rate
    return PlanCost(totals[0], totals[1], totals[2], hit_rates)


def eligible_models(line: WorkloadLine, catalog: Catalog) -> list[Model]:
    """Recommendable models whose tier for this task meets the requirement and that fit."""
    max_tier = MAX_TIER[line.quality]
    result = []
    for model_id, model in catalog.models.items():
        if model_id == line.model_id or not catalog.is_recommendable(model_id):
            continue
        tier = catalog.tier(model_id, line.task_type)
        if tier is None or tier > max_tier:
            continue
        if not model.fits(line.avg_input_tokens, line.avg_output_tokens):
            continue
        result.append(model)
    return result


def routing_target(line: WorkloadLine, catalog: Catalog, current: Model) -> Model | None:
    """Cheapest recommendable model rated for this task at any tier, cheaper than current."""
    shape = _shape(line)
    current_price = list_request_cost(current, shape)
    best: tuple[float, Model] | None = None
    for model_id, model in catalog.models.items():
        if model_id == current.id or not catalog.is_recommendable(model_id):
            continue
        if catalog.tier(model_id, line.task_type) is None:
            continue
        if not model.fits(line.avg_input_tokens, line.avg_output_tokens):
            continue
        price = list_request_cost(model, shape)
        if price >= current_price:
            continue
        if best is None or price < best[0]:
            best = (price, model)
    return None if best is None else best[1]


def optimize_line(index: int, line: WorkloadLine, catalog: Catalog) -> LineResult:
    current = catalog.models.get(line.model_id)
    if current is None:
        raise EngineInputError(f"Line {index + 1}: unknown model '{line.model_id}'")
    if not current.fits(line.avg_input_tokens, line.avg_output_tokens):
        raise EngineInputError(
            f"Line {index + 1}: {line.avg_input_tokens + line.avg_output_tokens:,} tokens per "
            f"request exceed {current.name}'s limits"
        )

    keep = Plan("keep", ((current, 1.0),))
    keep_cost = evaluate_plan(keep, line)
    current_list = keep_cost.list_cost

    candidates = eligible_models(line, catalog)
    ranked = rank_switches(line, current, candidates)
    plans: list[tuple[Plan, PlanCost]] = [(keep, keep_cost)]
    for model, cost in ranked:
        if cost.list_cost < current_list:  # a downgrade must be cheaper at list price
            plans.append((Plan("switch", ((model, 1.0),)), cost))

    share = line.routing_share if line.routing_share is not None else ROUTING_SHARE[line.task_type]
    small = routing_target(line, catalog, current) if share > 0 else None
    if small is not None:
        plan = Plan("route", ((current, 1.0 - share), (small, share)))
        plans.append((plan, evaluate_plan(plan, line)))

    # Strictly cheaper wins; ties keep the earlier (simpler) plan: keep < switch < route.
    best_plan, best_cost = plans[0]
    for plan, cost in plans[1:]:
        if cost.final_cost < best_cost.final_cost - 1e-9:
            best_plan, best_cost = plan, cost

    model_choice = current_list - best_cost.list_cost
    levers = LeverSavings(
        downgrade=model_choice if best_plan.action == "switch" else 0.0,
        routing=model_choice if best_plan.action == "route" else 0.0,
        caching=best_cost.list_cost - best_cost.cached_cost,
        batch=best_cost.cached_cost - best_cost.final_cost,
    )
    target = best_plan.segments[0][0]
    routed = best_plan.segments[1][0] if best_plan.action == "route" else None
    commitment = COMMITMENT_DISCOUNT * best_cost.final_cost

    return LineResult(
        index=index,
        label=line.label,
        model_id=current.id,
        model_name=current.name,
        task_type=line.task_type,
        quality=line.quality,
        current_monthly=current_list,
        action=best_plan.action,
        target_model_id=target.id,
        target_model_name=target.name,
        routed_model_id=routed.id if routed else None,
        routed_model_name=routed.name if routed else None,
        routing_share=share if routed else 0.0,
        levers=levers,
        optimized_monthly=best_cost.final_cost,
        commitment_savings=commitment,
        optimized_with_commitment=best_cost.final_cost - commitment,
        reason=_reason(line, catalog, current, best_plan, levers, current_list),
        options=_top_options(line, catalog, current, ranked),
        assumptions=_line_assumptions(line, catalog, best_plan, best_cost, share),
        warnings=_warnings(line, catalog, current, candidates, best_plan),
    )


def optimize_workload(workload: Workload, catalog: Catalog | None = None) -> WorkloadReport:
    catalog = catalog or load_catalog()
    lines = [optimize_line(i, line, catalog) for i, line in enumerate(workload.lines)]
    current = sum(r.current_monthly for r in lines)
    optimized = sum(r.optimized_monthly for r in lines)
    commitment = sum(r.commitment_savings for r in lines)
    levers = LeverSavings(
        downgrade=sum(r.levers.downgrade for r in lines),
        routing=sum(r.levers.routing for r in lines),
        caching=sum(r.levers.caching for r in lines),
        batch=sum(r.levers.batch for r in lines),
    )
    savings = current - optimized
    savings_with_commitment = savings + commitment
    totals = WorkloadTotals(
        current_monthly=current,
        optimized_monthly=optimized,
        commitment_savings=commitment,
        optimized_with_commitment=optimized - commitment,
        monthly_savings=savings,
        monthly_savings_with_commitment=savings_with_commitment,
        annual_savings=savings * 12,
        annual_savings_with_commitment=savings_with_commitment * 12,
        levers=levers,
    )
    return WorkloadReport(
        pricing_version=catalog.pricing_version,
        tiers_version=catalog.tiers_version,
        lines=lines,
        totals=totals,
        verdict=verdict_for(savings, savings_with_commitment),
        lever_order=LEVER_ORDER,
        assumptions=[
            "Current spend is priced at list rates with no prompt caching or batch use, the "
            "situation the brief describes. Teams already caching will see smaller caching savings.",
            "A month is 30 days; traffic is spread evenly across it for cache hit-rate estimates.",
            f"Meterline committed capacity: a flat {COMMITMENT_DISCOUNT:.0%} off the spend left "
            "after the self-serve levers (an assumption set by the brief, not a quoted price).",
            ROUTING_SHARE_REASON,
        ],
    )


def verdict_for(self_serve_savings: float, savings_with_commitment: float) -> Verdict:
    """Meterline CTA above $1,000/month; honest 'already efficient' below $50/month self-serve."""
    if savings_with_commitment > METERLINE_THRESHOLD_USD:
        return "meterline"
    if self_serve_savings < EFFICIENT_THRESHOLD_USD:
        return "efficient"
    return "savings"


# --- explanation helpers (deterministic text, no LLM) ---------------------------------


def _shape(line: WorkloadLine) -> RequestShape:
    return RequestShape(line.avg_input_tokens, line.avg_output_tokens, line.cached_prefix_share)


def _reason(
    line: WorkloadLine,
    catalog: Catalog,
    current: Model,
    plan: Plan,
    levers: LeverSavings,
    current_list: float,
) -> str:
    task = TASK_LABELS[line.task_type]
    req = REQUIREMENT_LABELS[line.quality]
    if plan.action == "switch":
        target = plan.segments[0][0]
        tier = catalog.tier(target.id, line.task_type)
        pct = levers.downgrade / current_list * 100 if current_list else 0.0
        return (
            f"{target.name} is rated tier {tier} for {task}, which meets '{req}', and is "
            f"{pct:.0f}% cheaper than {current.name} at list price."
        )
    if plan.action == "route":
        small, share = plan.segments[1]
        return (
            f"'{req}' keeps {current.name} on most traffic; routing an assumed {share:.0%} of "
            f"easy {task} requests to {small.name} cuts the bill without moving the hard ones."
        )
    applied = [
        name for name, value in (("caching", levers.caching), ("batch", levers.batch)) if value > 0.005
    ]
    if applied:
        return (
            f"No cheaper model meets '{req}' for {task}, so {current.name} stays; the savings come "
            f"from {' and '.join(applied)}."
        )
    return f"{current.name} is already the most economical choice we can defend for '{req}' {task}."


def rank_switches(
    line: WorkloadLine, current: Model, candidates: list[Model]
) -> list[tuple[Model, PlanCost]]:
    """Candidates by optimised cost; ties go to the current provider (easier migration), then id."""
    scored = [(m, evaluate_plan(Plan("switch", ((m, 1.0),)), line)) for m in candidates]
    scored.sort(
        key=lambda item: (
            round(item[1].final_cost, 9),
            item[0].provider != current.provider,
            item[0].id,
        )
    )
    return scored


def _top_options(
    line: WorkloadLine, catalog: Catalog, current: Model, ranked: list[tuple[Model, PlanCost]]
) -> list[ModelOption]:
    options = []
    for model, cost in ranked[:3]:
        tier = catalog.tier(model.id, line.task_type) or 3
        options.append(
            ModelOption(
                model_id=model.id,
                model_name=model.name,
                provider=catalog.providers[model.provider].name,
                tier=tier,
                monthly_cost=cost.final_cost,
                list_monthly_cost=cost.list_cost,
                same_provider=model.provider == current.provider,
                tradeoff=_tradeoff(model, current, tier, catalog),
            )
        )
    return options


def _tradeoff(model: Model, current: Model, tier: int, catalog: Catalog) -> str:
    quality = {1: "Frontier quality", 2: "Strong quality, a step below frontier", 3: "Efficient tier"}[tier]
    switching = (
        "same provider, so the API and billing stay the same"
        if model.provider == current.provider
        else f"moves you to {catalog.providers[model.provider].name} (new API key, eval your prompts first)"
    )
    return f"{quality}; {switching}."


def _line_assumptions(
    line: WorkloadLine, catalog: Catalog, plan: Plan, cost: PlanCost, share: float
) -> list[str]:
    notes = []
    for model, _ in plan.segments:
        hit = cost.hit_rates.get(model.id, 0.0)
        provider = catalog.providers[model.provider]
        if line.cached_prefix_share > 0:
            notes.append(
                f"{model.name}: estimated {hit:.0%} cache hit rate from your request volume and a "
                f"{model.cache_ttl_minutes:g}-minute cache lifetime."
            )
        if line.batchable_share > 0:
            notes.append(f"{model.name}: deferrable traffic priced at {provider.batch_label} rates.")
        if model.price_note:
            notes.append(f"{model.name}: {model.price_note}")
    if plan.action == "route":
        notes.append(f"Routing share {share:.0%} of requests treated as easy ({ROUTING_SHARE_REASON})")
    return notes


def _warnings(
    line: WorkloadLine, catalog: Catalog, current: Model, candidates: list[Model], plan: Plan
) -> list[str]:
    warnings = []
    task = TASK_LABELS[line.task_type]
    req = REQUIREMENT_LABELS[line.quality]
    current_tier = catalog.tier(current.id, line.task_type)
    if current.status != "current":
        warnings.append(
            f"{current.name} is a {current.status} model with no sourced quality tier in our table; "
            "recommendations only use current models that have one."
        )
    elif current_tier is None or current_tier > MAX_TIER[line.quality]:
        warnings.append(
            f"We have no sourced tier placing {current.name} at '{req}' for {task}; "
            "recommendations only use models that are."
        )
    if not candidates:
        warnings.append(f"No other model in our catalogue meets '{req}' for {task} at this request size.")
    band = current.band_for(line.avg_input_tokens)
    prefix = line.avg_input_tokens * line.cached_prefix_share
    if 0 < prefix < current.cache_min_tokens and band.cache_read is not None and plan.action == "keep":
        warnings.append(
            f"Your repeated prefix (~{prefix:,.0f} tokens) is below {current.name}'s "
            f"{current.cache_min_tokens:,}-token caching minimum, so it can't be cached."
        )
    return warnings
