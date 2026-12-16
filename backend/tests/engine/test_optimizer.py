"""Tests for lever ordering, recommendations and the no-double-counting guarantee."""

import random

import pytest
from pydantic import ValidationError

from app.engine.assumptions import ROUTING_SHARE
from app.engine.catalog import Catalog, load_catalog
from app.engine.costing import RequestShape, list_request_cost, segment_cost
from app.engine.optimizer import EngineInputError, optimize_line, optimize_workload, verdict_for
from app.engine.types import MAX_TIER, QualityRequirement, TaskType, Workload, WorkloadLine
from tests.engine.conftest import LineFactory, catalog_with_provider


def test_current_monthly_cost_is_requests_times_list_price(catalog: Catalog, make_line: LineFactory) -> None:
    line = make_line(requests_per_month=100_000, avg_input_tokens=2_000, avg_output_tokens=500)
    result = optimize_line(0, line, catalog)
    # 100k x (2,000 x $10 + 500 x $30) / 1M = $3,500
    assert result.current_monthly == pytest.approx(3_500.0)


def test_downgrade_picks_cheapest_model_that_meets_requirement(
    catalog: Catalog, make_line: LineFactory
) -> None:
    result = optimize_line(0, make_line(quality="good_enough", task_type="summarization"), catalog)
    assert result.action == "switch"
    assert result.target_model_id == "mid"  # tiny is cheaper but only tier 3
    # mid list: 100k x (2,000 x $2 + 500 x $6) / 1M = $700
    assert result.levers.downgrade == pytest.approx(3_500.0 - 700.0)
    assert result.options[0].model_id == result.target_model_id


def test_cheapest_requirement_allows_tier_three(catalog: Catalog, make_line: LineFactory) -> None:
    result = optimize_line(0, make_line(quality="cheapest"), catalog)
    assert result.target_model_id == "tiny"


def test_frontier_requirement_routes_easy_share_instead_of_switching(
    catalog: Catalog, make_line: LineFactory
) -> None:
    result = optimize_line(0, make_line(quality="frontier", task_type="chat"), catalog)
    share = ROUTING_SHARE[TaskType.CHAT]
    assert result.action == "route"
    assert result.target_model_id == "big"
    assert result.routed_model_id == "tiny"
    assert result.levers.downgrade == 0.0
    tiny_monthly = 100_000 * (2_000 * 0.1 + 500 * 0.4) / 1e6
    assert result.levers.routing == pytest.approx(share * (3_500.0 - tiny_monthly))


def test_caching_is_priced_on_the_recommended_model_not_the_replaced_one(
    catalog: Catalog, make_line: LineFactory
) -> None:
    """Double-counting guard: no caching savings are claimed on a model we told you to leave."""
    line = make_line(
        quality="good_enough", task_type="summarization", avg_input_tokens=10_000, cached_prefix_share=0.8
    )
    result = optimize_line(0, line, catalog)
    assert result.target_model_id == "mid"
    shape = RequestShape(10_000, 500, 0.8)
    mid_seg = segment_cost(catalog.models["mid"], shape, 100_000, 0.0)
    big_seg = segment_cost(catalog.models["big"], shape, 100_000, 0.0)
    assert result.levers.caching == pytest.approx(mid_seg.list_cost - mid_seg.cached_cost)
    # Naively adding big's caching saving to the downgrade would claim more than is real.
    naive = result.levers.downgrade + (big_seg.list_cost - big_seg.cached_cost)
    assert result.levers.downgrade + result.levers.caching < naive
    assert result.current_monthly - result.optimized_monthly == pytest.approx(result.levers.total())


def test_levers_never_double_count_on_real_catalogue() -> None:
    """Property: over random workloads, lever savings are non-negative and sum exactly to the total."""
    catalog = load_catalog()
    rng = random.Random(20261216)  # noqa: S311 - seeded, reproducible test data
    model_ids = list(catalog.models)
    for _ in range(400):
        model = catalog.models[rng.choice(model_ids)]
        limit = model.context_window or 1_000_000
        input_tokens = rng.randint(50, min(200_000, limit - 2_000))
        line = WorkloadLine(
            model_id=model.id,
            requests_per_month=rng.choice([10, 1_000, 50_000, 2_000_000]),
            avg_input_tokens=input_tokens,
            avg_output_tokens=rng.randint(1, 1_500),
            task_type=rng.choice(list(TaskType)),
            quality=rng.choice(list(QualityRequirement)),
            cached_prefix_share=rng.random(),
            batchable_share=rng.random(),
        )
        result = optimize_line(0, line, catalog)
        levers = result.levers
        assert min(levers.downgrade, levers.routing, levers.caching, levers.batch) >= -1e-9
        assert levers.downgrade == 0.0 or levers.routing == 0.0  # alternatives, never both
        assert result.current_monthly - result.optimized_monthly == pytest.approx(levers.total(), abs=1e-6)
        assert result.optimized_monthly <= result.current_monthly + 1e-9


def test_never_recommends_a_model_below_the_required_tier() -> None:
    catalog = load_catalog()
    for task in TaskType:
        for quality in QualityRequirement:
            line = WorkloadLine(
                model_id="claude-fable-5-2",
                requests_per_month=100_000,
                avg_input_tokens=4_000,
                avg_output_tokens=400,
                task_type=task,
                quality=quality,
                cached_prefix_share=0.5,
                batchable_share=0.5,
            )
            result = optimize_line(0, line, catalog)
            for option in result.options:
                assert option.tier <= MAX_TIER[quality]
            if result.action == "switch":
                tier = catalog.tier(result.target_model_id, task)
                assert tier is not None and tier <= MAX_TIER[quality]


def test_committed_capacity_is_twenty_percent_of_optimised_spend(
    catalog: Catalog, make_line: LineFactory
) -> None:
    result = optimize_line(0, make_line(cached_prefix_share=0.5, batchable_share=0.3), catalog)
    assert result.commitment_savings == pytest.approx(0.20 * result.optimized_monthly)
    assert result.optimized_with_commitment == pytest.approx(0.80 * result.optimized_monthly)


def test_zero_prefix_and_zero_batch_share_give_no_caching_or_batch_savings(
    catalog: Catalog, make_line: LineFactory
) -> None:
    result = optimize_line(0, make_line(cached_prefix_share=0.0, batchable_share=0.0), catalog)
    assert result.levers.caching == 0.0
    assert result.levers.batch == 0.0


def test_context_window_excludes_models_that_cannot_fit(catalog: Catalog, make_line: LineFactory) -> None:
    result = optimize_line(0, make_line(quality="cheapest", avg_input_tokens=50_000), catalog)
    assert "tiny" not in {o.model_id for o in result.options}  # tiny has a 32K window
    assert result.target_model_id != "tiny"


def test_top_options_are_sorted_capped_at_three_and_exclude_current(
    catalog: Catalog, make_line: LineFactory
) -> None:
    result = optimize_line(0, make_line(quality="cheapest"), catalog)
    costs = [o.monthly_cost for o in result.options]
    assert costs == sorted(costs)
    assert len(result.options) <= 3
    assert "big" not in {o.model_id for o in result.options}


def test_legacy_current_model_gets_a_warning_and_is_never_a_target(
    catalog: Catalog, make_line: LineFactory
) -> None:
    result = optimize_line(0, make_line(model_id="legacy"), catalog)
    assert any("legacy" in w for w in result.warnings)
    assert "legacy" not in {o.model_id for o in result.options}


def test_unknown_model_and_oversized_request_raise_engine_errors(
    catalog: Catalog, make_line: LineFactory
) -> None:
    with pytest.raises(EngineInputError, match="unknown model"):
        optimize_line(0, make_line(model_id="gpt-9000"), catalog)
    with pytest.raises(EngineInputError, match="exceed"):
        optimize_line(0, make_line(model_id="tiny", avg_input_tokens=40_000), catalog)


@pytest.mark.parametrize(
    "override",
    [
        {"requests_per_month": 0},
        {"avg_input_tokens": -5},
        {"cached_prefix_share": 1.5},
        {"batchable_share": -0.1},
        {"task_type": "poetry"},
        {"quality": "best"},
        {"unexpected": "field"},
    ],
)
def test_invalid_line_inputs_are_rejected(make_line: LineFactory, override: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        make_line(**override)


def test_workload_needs_between_one_and_twenty_lines() -> None:
    with pytest.raises(ValidationError):
        Workload(lines=[])


def test_verdict_thresholds_follow_the_brief() -> None:
    assert verdict_for(self_serve_savings=30.0) == "efficient"
    assert verdict_for(self_serve_savings=400.0) == "savings"
    # Meterline's own 20% must not push a team over the $1,000 line: only self-serve savings count.
    assert verdict_for(self_serve_savings=900.0) == "savings"
    assert verdict_for(self_serve_savings=1_200.0) == "meterline"


def test_automatic_caching_is_already_in_current_spend_not_claimed_as_saving(make_line: LineFactory) -> None:
    """A provider that caches by default gives that discount today; we must not sell it as a lever."""
    auto = catalog_with_provider("p", automatic_caching=True)
    line = make_line(quality="frontier", avg_input_tokens=10_000, cached_prefix_share=0.8, routing_share=0.0)
    result = optimize_line(0, line, auto)
    seg = segment_cost(auto.models["big"], RequestShape(10_000, 500, 0.8), 100_000, 0.0)
    assert result.action == "keep"
    assert result.current_monthly == pytest.approx(seg.cached_cost)
    assert result.current_monthly < seg.list_cost
    assert result.levers.caching == 0.0
    assert result.optimized_monthly == pytest.approx(result.current_monthly)


def test_offpeak_hours_are_in_current_spend_and_only_deferral_counts_as_batch(
    make_line: LineFactory,
) -> None:
    # 42 of 168 hours at peak: evenly spread traffic already pays off-peak rates 75% of the time.
    offpeak = catalog_with_provider("q", peak_hours_per_week=42)
    line = make_line(model_id="tiny", quality="cheapest", batchable_share=1.0, routing_share=0.0)
    result = optimize_line(0, line, offpeak)
    peak = (2_000 * 0.1 + 500 * 0.4) / 1e6
    off = (2_000 * 0.05 + 500 * 0.2) / 1e6
    assert result.current_monthly == pytest.approx(100_000 * (0.25 * peak + 0.75 * off))
    assert result.optimized_monthly == pytest.approx(100_000 * off)
    assert result.levers.batch == pytest.approx(100_000 * 0.25 * (peak - off))


def test_routing_alternative_is_reported_when_a_switch_wins(catalog: Catalog, make_line: LineFactory) -> None:
    result = optimize_line(0, make_line(quality="good_enough", task_type="summarization"), catalog)
    assert result.action == "switch"
    alt = result.routing_alternative
    assert alt is not None
    assert alt.routed_model_id == "tiny"
    assert alt.routing_share == ROUTING_SHARE[TaskType.SUMMARIZATION]
    assert alt.monthly_savings == pytest.approx(result.current_monthly - alt.monthly_cost)
    assert alt.monthly_cost > result.optimized_monthly  # it lost to the switch


def test_announced_price_change_on_current_model_is_flagged(make_line: LineFactory) -> None:
    catalog = load_catalog()
    line = make_line(model_id="gemini-3.8-flash")
    result = optimize_line(0, line, catalog)
    assert any("1 Jan 2027" in w for w in result.warnings)


def test_workload_totals_add_up_across_lines(catalog: Catalog, make_line: LineFactory) -> None:
    workload = Workload(
        lines=[
            make_line(quality="good_enough", cached_prefix_share=0.5),
            make_line(quality="frontier", batchable_share=1.0, task_type="classification"),
        ]
    )
    report = optimize_workload(workload, catalog)
    totals = report.totals
    assert totals.current_monthly == pytest.approx(sum(r.current_monthly for r in report.lines))
    assert totals.monthly_savings == pytest.approx(totals.levers.total())
    assert totals.annual_savings == pytest.approx(12 * totals.monthly_savings)
    big_list = list_request_cost(catalog.models["big"], RequestShape(2_000, 500, 0.0)) * 100_000
    assert totals.current_monthly == pytest.approx(2 * big_list)
