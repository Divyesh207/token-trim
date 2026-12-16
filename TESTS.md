# Tests

This file lists every automated test, what it covers, and how to run it. CI runs all of them on every push to `main` ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

**Totals:** 37 test functions in 6 backend files, plus 5 frontend tests. One parametrised backend test runs 7 cases, so pytest reports **42** backend results. All pass as of 2026-12-16.

Brief requirements:
- **At least 5 cost-engine tests, including one proving no double-counting:** 31 engine test results (B1–B31). Double-counting is covered by B13 and B14.
- **At least 2 tests on validating LLM output:** not written yet. These land with the intake feature in Phase 4.

## How to run

```bash
cd backend  && uv run pytest          # Python: engine, catalogue, API
cd frontend && npm test               # Vitest
```

The engine maths tests use a small **synthetic catalogue** with round-number prices ([`backend/tests/engine/conftest.py`](backend/tests/engine/conftest.py)). Expected values can be checked by hand, and the tests don't break when real prices change. Separate tests check the real, source-cited catalogue.

## Backend: cost maths (`backend/tests/engine/test_costing.py`)

| # | Test | Covers |
|---|---|---|
| B1 | `test_list_cost_is_tokens_times_price_per_million` | Current cost = tokens × price per 1M (hand-checked: $0.016 per request) |
| B2 | `test_long_prompt_uses_the_higher_price_band` | Long-context price bands switch at the right token count |
| B3 | `test_cache_hit_rate_follows_poisson_arrivals` | Hit-rate formula, zero traffic, very low traffic |
| B4 | `test_caching_discounts_only_the_repeated_prefix` | Caching applies cache-read/write prices to the prefix only |
| B5 | `test_prefix_below_provider_minimum_is_not_cached` | Provider minimum cacheable length is enforced |
| B6 | `test_caching_never_costs_more_than_not_caching` | With write premiums and few hits, caching is declined |
| B7 | `test_batch_stacks_with_caching_only_where_documented` | Batch + cache stacking vs non-stacking providers (takes the cheaper) |
| B8 | `test_segment_stages_are_monotonic` | list ≥ cached ≥ final for every segment |

## Backend: optimizer and levers (`backend/tests/engine/test_optimizer.py`)

| # | Test | Covers |
|---|---|---|
| B9 | `test_current_monthly_cost_is_requests_times_list_price` | Current monthly spend (hand-checked: $3,500) |
| B10 | `test_downgrade_picks_cheapest_model_that_meets_requirement` | Downgrade lever amount and target; recommendation = option #1 |
| B11 | `test_cheapest_requirement_allows_tier_three` | "cheapest that works" opens tier 3 |
| B12 | `test_frontier_requirement_routes_easy_share_instead_of_switching` | Routing lever: assumed share, target, exact saving |
| B13 | `test_caching_is_priced_on_the_recommended_model_not_the_replaced_one` | **No double-counting**: caching is counted on the new model only, and the total is below the naive sum |
| B14 | `test_levers_never_double_count_on_real_catalogue` | **No double-counting (property test)**: across 400 random workloads, levers are ≥ 0, downgrade and routing never both apply, and the sum equals current − optimised |
| B15 | `test_never_recommends_a_model_below_the_required_tier` | Every task × quality combination: no option or switch below the required tier |
| B16 | `test_committed_capacity_is_twenty_percent_of_optimised_spend` | Meterline 20% lever |
| B17 | `test_zero_prefix_and_zero_batch_share_give_no_caching_or_batch_savings` | Edge case: no inputs means no invented savings |
| B18 | `test_context_window_excludes_models_that_cannot_fit` | Context-window limit respected |
| B19 | `test_top_options_are_sorted_capped_at_three_and_exclude_current` | Top-3 comparison |
| B20 | `test_legacy_current_model_gets_a_warning_and_is_never_a_target` | Legacy models: warning, never recommended |
| B21 | `test_unknown_model_and_oversized_request_raise_engine_errors` | Unknown model; request larger than the current model's context |
| B22–B28 | `test_invalid_line_inputs_are_rejected[...]` (7 cases) | Zero requests, negative tokens, shares outside 0–1, bad enums, unknown fields |
| B29 | `test_workload_needs_between_one_and_twenty_lines` | Workload size limits |
| B30 | `test_verdict_thresholds_follow_the_brief` | Results verdict: >$1,000 Meterline CTA, <$50 "already efficient" |
| B31 | `test_workload_totals_add_up_across_lines` | Multi-line totals, annual = 12 × monthly |

## Backend: catalogue integrity

| # | File · Test | Covers |
|---|---|---|
| B32 | `test_catalog.py` · `test_catalogue_covers_the_six_required_providers_with_three_sizes` | All 6 required providers, each with a flagship and a small model |
| B33 | `test_catalog.py` · `test_every_provider_cites_official_https_sources_checked_this_week` | Every provider has https pricing, caching and batch sources, checked in the submission week |
| B34 | `test_catalog.py` · `test_prices_are_internally_consistent` | Positive prices; cache read < input; batch ≤ standard |
| B35 | `test_catalog.py` · `test_recommendable_models_have_tiers_context_and_evidence` | Recommendable models have tiers and cited evidence; preview and legacy are excluded |
| B36 | `test_catalog.py` · `test_unsorted_price_bands_are_rejected` | Catalogue validation rejects malformed price bands |
| B37 | `test_pricing_doc.py` · `test_pricing_sources_doc_matches_the_catalogue` | PRICING_SOURCES.md is regenerated whenever prices change |

## Backend: API (`backend/tests/test_engine_api.py`, `backend/tests/test_health.py`)

| # | Test | Covers |
|---|---|---|
| B38 | `test_models_endpoint_lists_catalogue` | `GET /api/models` |
| B39 | `test_estimate_endpoint_returns_report` | `POST /api/estimate` end to end |
| B40 | `test_estimate_rejects_unknown_model_and_bad_shares` | 422 on bad input |
| B41 | `test_health_returns_ok_and_version` | `/api/health` |
| B42 | `test_unknown_api_route_is_404` | Unknown routes return 404 |

## Frontend (`frontend/src/lib/format.test.ts`)

| # | Test | Covers |
|---|---|---|
| F1 | uses whole dollars for large amounts | Currency formatting ≥ $100 |
| F2 | keeps cents for small amounts | Currency formatting < $100 |
| F3 | renders a dash for non-finite input | NaN/Infinity guard |
| F4 | compacts large counts | 40000 → "40K" |
| F5 | rounds shares to whole percents | 0.354 → "35%" |

## Still to come

- **Phase 4:** at least 2 tests on validating LLM intake output (schema pass/fail, fallback on invalid JSON or timeout), plus rate-limit and spend-cap tests.
- **Phase 5:** report persistence, PII stripping on public reports, OG image endpoint.
