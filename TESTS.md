# Tests

This file lists every automated test, what it covers, and how to run it. CI runs all of them on every push to `main` ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

**Totals:** 122 backend results (92 test functions in 8 files; eight are parametrised) and 42 frontend tests in 8 files. All pass as of 2026-12-19.

Brief requirements:
- **At least 5 cost-engine tests, including one proving no double-counting:** 31 engine test results (B1–B31). Double-counting is covered by B13 and B14.
- **At least 2 tests on validating LLM output:** B47–B57 (see the AI intake section).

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
| B30 | `test_verdict_thresholds_follow_the_brief` | Results verdict on self-serve savings: >$1,000 Meterline CTA, <$50 "already efficient"; the Meterline discount doesn't count |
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
| B41 | `test_health_returns_ok_and_version` | `/api/health`, including config presence flags that are booleans only (no secret values) |
| B42 | `test_unknown_api_route_is_404` | Unknown routes return 404 |
| B121 | `test_landing_page_example_matches_the_engine` | The landing page's example figures (`frontend/src/data/example.json`) equal what the engine calculates, so a price change can't leave them stale |
| B122 | `test_every_app_route_is_served_by_vercel_and_unknown_urls_are_not` | Every app route has a Vercel rewrite, and unknown URLs fall through to `404.html` with a real 404 status |
| B73 | `test_database_url_is_read_from_the_vercel_neon_prefixed_name` | `TOKEN_TRIM_DATABASE_URL` (Vercel's Neon integration with a project prefix) is read as the database URL |
| B74–B77 | `test_app_env_production_tolerates_dashboard_typing[...]` (4 cases) | `APP_ENV` typed as `Production`, with spaces or with quotes still switches production mode on |

## Backend: engine corrections added 17 Dec (`backend/tests/engine/test_optimizer.py`)

| # | Test | What it proves |
|---|---|---|
| B43 | `test_automatic_caching_is_already_in_current_spend_not_claimed_as_saving` | A provider that caches by default: current spend includes the cache discount and the caching lever is $0 |
| B44 | `test_offpeak_hours_are_in_current_spend_and_only_deferral_counts_as_batch` | Off-peak pricing (DeepSeek-style): evenly spread traffic already gets it; only deferral counts as batch |
| B45 | `test_routing_alternative_is_reported_when_a_switch_wins` | Routing isn't hidden when a switch wins; its saving is current − its cost |
| B46 | `test_announced_price_change_on_current_model_is_flagged` | Gemini 3.8 Flash's January price is flagged on the line |

## Backend: AI intake and abuse protection (`backend/tests/intake/test_intake.py`)

The LLM is replaced with a fake that returns canned replies, so these tests check how our code handles good, broken and hostile model output without calling Groq. The brief asks for at least 2 LLM-output validation tests: B47–B57 cover it.

| # | Test | What it proves |
|---|---|---|
| B47 | `test_valid_output_becomes_review_lines_with_inferred_fields_marked` | **LLM output:** a valid reply becomes form lines; fields the user didn't state are marked inferred |
| B48–B54 | `test_malformed_output_is_rejected_and_the_user_falls_back_to_the_form[...]` (7 cases) | **LLM output:** not JSON, markdown-wrapped JSON, wrong type, value outside an enum, extra field, missing fields, wrong top-level key: all rejected with `ai_invalid_output` |
| B55 | `test_out_of_range_values_and_unknown_models_are_dropped_for_the_user_to_fill` | **LLM output:** an unknown model id, zero requests, a 50M-token prompt and a 1.7 share are emptied and listed as missing, never passed on; junk names in `stated` are ignored |
| B56 | `test_stated_values_must_appear_in_the_users_text` | **LLM output:** the model can't mark a converted or invented number as "stated". A number counts only if it's written in the description (40k, 3,000, 70%) |
| B57 | `test_empty_extraction_returns_a_helpful_warning_not_an_error` | **LLM output:** no workload found gives a hint, not an error |
| B58 | `test_more_than_twenty_lines_are_truncated` | **LLM output:** at most 20 lines, with a warning |
| B59 | `test_parse_extraction_raises_on_invalid_json` | Parser rejects truncated JSON |
| B60 | `test_llm_timeout_falls_back_and_keeps_the_reservation` | Timeout gives `ai_failed`; the possibly billed reservation stays in the ledger |
| B61 | `test_llm_refusal_releases_the_reservation` | A call Groq refused doesn't count against the cap |
| B62 | `test_successful_call_settles_to_its_real_cost` | The ledger is corrected to the real token cost at the catalogue's list price |
| B63 | `test_daily_spend_cap_blocks_calls_before_reaching_the_llm` | When the cap is reached: `503 daily_cap_reached`, and the LLM is never called |
| B64 | `test_rate_limit_per_ip` | 6th request in a minute gets `429` with `Retry-After`; other IPs are unaffected |
| B65 | `test_input_length_is_capped` | Over 2,000 or under 15 characters: `422`, no LLM call |
| B66 | `test_ai_switched_off_returns_unavailable` | AI off: `503 ai_unavailable` (the form still works) |
| B67 | `test_production_without_a_database_fails_closed` | Production with no database has no store, so the intake is off rather than uncapped |
| B68 | `test_memory_store_spend_cap_is_never_exceeded` | Reservations stop at the cap |
| B69 | `test_groq_schema_rejection_is_reported_as_invalid_output` | Groq's `400 json_validate_failed` is treated as invalid output |
| B70 | `test_json_schema_matches_the_pydantic_model` | The schema sent to the LLM and the validator agree field for field |
| B71 | `test_prompts_doc_quotes_the_live_prompt` | PROMPTS.md contains the prompt the code sends |
| B72 | `test_production_refuses_the_placeholder_ip_salt` | Production won't hash IPs with the known development salt (reversible), so the intake stays off until a real salt is set |

Not covered by automated tests: `PostgresStore` SQL runs only against a real database. It was checked by hand on the live site against Neon on 17 Dec 2026. Seven intakes were sent within a minute:

- Requests 1–4 succeeded.
- Request 5 hit Groq's own free-tier limit and got the fallback message.
- Requests 6–7 got `429` with `Retry-After`.
- The `llm_spend_daily` row showed 5 calls and $0.003313 committed: four real costs, and the refused call's reservation released.

## Backend: saved reports, sharing and leads (`backend/tests/test_reports.py`)

The database is replaced by the in-memory repository and the email provider by a recorder, so these tests check what gets stored, what the public sees, and what happens when the provider fails or the form is abused.

| # | Test | What it proves |
|---|---|---|
| B78 | `test_report_is_saved_with_the_engine_result_workload_and_pricing_version` | **Report creation and retrieval:** the stored report has the server-computed result, the workload and the pricing version, and the public endpoint returns them |
| B79 | `test_report_ids_are_unique_random_and_url_safe` | **Unique URLs:** 15 reports get 15 different 11-character URL-safe ids |
| B80 | `test_client_supplied_numbers_are_never_stored` | A forged `totals` in the request is rejected; only the server's numbers are saved |
| B81–B84 | `test_unknown_or_malformed_report_ids_are_404[...]` (4 cases) | Unknown, malformed, SQL-looking and over-long ids get 404 |
| B85 | `test_report_creation_is_rate_limited_per_ip` | The 21st report in a minute gets 429 |
| B86 | `test_saving_is_switched_off_without_storage` | No database: 503 `storage_unavailable` (the page then calculates without saving) |
| B87 | `test_public_report_never_contains_email_or_company` | **Public privacy:** after a lead with email and company, neither appears in the public JSON or the share page, and a label naming the company or an email is redacted |
| B88 | `test_share_page_has_open_graph_and_x_card_tags` | **Link preview:** `/r/{id}` has the savings title, `og:image`, `og:url` and `twitter:card=summary_large_image`, keeps the app's script, and replaces the generic title |
| B89 | `test_share_page_for_unknown_report_is_404_and_noindex` | A missing report's page is 404 and `noindex`, with no image tag |
| B90 | `test_share_page_falls_back_when_index_html_is_unavailable` | If the app shell can't be fetched, a minimal page with the same tags is served |
| B91 | `test_index_html_is_only_fetched_from_our_own_origins` | A spoofed Host header can't make the server fetch another site |
| B92 | `test_og_image_is_a_1200x630_png_that_differs_per_report` | **OG image generation:** a 1200×630 PNG, immutable cache header, different per report, 404 for unknown ids |
| B93 | `test_lead_is_stored_and_emailed_with_the_report_link` | **Lead creation:** email normalised, company trimmed, role and spend band stored; the email contains the report link |
| B94–B95 | `test_meterline_call_and_price_alert_requests_are_stored_and_confirmed[...]` (2 cases) | The Meterline call request and the price-drop signup are real stored leads with a confirmation email |
| B96–B103 | `test_lead_form_rejects_invalid_input[...]` (8 cases) | **Input validation:** bad or over-long email, over-long company, unknown role, spend band or purpose, extra fields: 422 and nothing stored |
| B104 | `test_honeypot_submission_looks_fine_but_stores_and_sends_nothing` | **Spam protection:** a filled honeypot gets a normal-looking reply, and nothing is stored or sent |
| B105 | `test_lead_for_unknown_report_is_404` | Leads must belong to a real report |
| B106 | `test_lead_form_is_rate_limited_per_ip` | **Lead-form rate limit:** the 6th lead in a minute gets 429 with `Retry-After` |
| B107 | `test_same_request_twice_is_not_stored_or_emailed_twice` | One lead and one email per address, report and purpose |
| B108 | `test_one_address_gets_at_most_three_emails_a_day` | The form can't be used to flood someone's inbox |
| B109 | `test_provider_failure_keeps_the_lead_and_says_so` | **Provider failure:** the lead is kept, marked `failed`, and the response gives the report link |
| B110 | `test_without_an_email_provider_leads_are_still_stored` | No email configured: leads are stored, marked `not_configured` |
| B111 | `test_resend_adapter_sends_the_expected_request` | **Email delivery:** the Resend request has the right URL, auth header, sender, recipient, subject, text and HTML |
| B112–B113 | `test_resend_adapter_raises_on_rejection[...]` (2 cases) | A 403 (unverified-domain rule) or 500 from Resend raises `EmailError` with the status |
| B114 | `test_resend_adapter_raises_when_unreachable` | A network failure raises `EmailError` rather than crashing the request |
| B115 | `test_smtp_adapter_sends_text_and_html_from_the_account_address` | **Email delivery (SMTP, used in production):** connects to the configured host and port, logs in, and sends a text + HTML message from `TokenTrim <account address>` to the lead |
| B116–B119 | `test_smtp_adapter_turns_every_failure_into_email_error[...]` (4 cases) | **Provider failure:** wrong app password, a rejected message (e.g. daily limit), a timeout and a refused recipient all become `EmailError`, so the lead is kept |
| B120 | `test_smtp_is_chosen_from_settings_and_app_password_spaces_are_removed` | `EMAIL_PROVIDER` picks SMTP or Resend, missing credentials switch email off, and the spaces Gmail shows in app passwords are ignored |

Not covered by automated tests: `PostgresReportRepo` SQL runs only against a real database, and real delivery needs the production Gmail credentials. Both are checked by hand on the live site (see BUILD_LOG.md for what was verified and when).

## Frontend (Vitest + Testing Library, `frontend/src/`)

| # | File | Test | Covers |
|---|---|---|---|
| F1–F5 | `lib/format.test.ts` | currency, compact count and percent formatting | Headline number formatting, NaN guard |
| F6 | `lib/format.test.ts` | shows at least two and at most four decimals | Per-1M-token price labels |
| F7 | `features/workload/draft.test.ts` | converts a valid draft into an API line | Form → API mapping, thousands separators, % → share |
| F8 | `features/workload/draft.test.ts` | reports every missing required field | Required-field validation |
| F9 | `features/workload/draft.test.ts` | rejects decimals, zero and values above the backend limits | Client validation mirrors backend limits |
| F10 | `features/workload/draft.test.ts` | the built-in example is valid | "Try an example" always works |
| F11 | `features/workload/draft.test.ts` | accepts a real draft and rejects tampered data | Guards on data read back from localStorage |
| F12 | `lib/storage.test.ts` | round-trips the form state so it survives a reload | **Form state persists across reloads** (brief requirement) |
| F13 | `lib/storage.test.ts` | ignores corrupt JSON and drops malformed lines | Corrupt storage never crashes the form |
| F14 | `lib/storage.test.ts` | stores the last report for the results page | Report hand-off to /results |
| F15 | `lib/storage.test.ts` | returns null when nothing usable is stored | Empty and invalid stored report |
| F16 | `features/results/levers.test.ts` | splits today's spend into remaining spend plus each lever | Chart segments sum to current spend |
| F17 | `features/results/levers.test.ts` | returns nothing for a zero-spend workload | Chart edge case |
| F18 | `lib/api.test.ts` | reads FastAPI string and validation-list errors | API error messages shown to users |
| F19 | `lib/api.test.ts` | throws ApiError with the server message on 422 | Server validation errors surface |
| F20 | `lib/api.test.ts` | turns a network failure into a readable message | Offline / unreachable API |
| F21 | `pages/ResultsPage.test.tsx` | asks the visitor to start an audit when there is no report | Empty state |
| F22 | `pages/ResultsPage.test.tsx` | shows headline numbers, the recommendation and the alternatives | Results page content |
| F23 | `pages/ResultsPage.test.tsx` | surfaces Meterline prominently above $1,000/month | High-savings verdict |
| F24 | `pages/ResultsPage.test.tsx` | says honestly when the setup is already efficient | Under-$50 verdict |
| F25 | `pages/AuditPage.test.tsx` | blocks submission and lists errors when required fields are empty | No API call on invalid input; aria-invalid set |
| F26 | `pages/AuditPage.test.tsx` | loads the example and saves edits to localStorage as the visitor types | Example loading and autosave |
| F27 | `features/workload/draft.test.ts` | maps AI fields to form fields, leaving missing ones empty and marking guesses | AI intake line → form line; missing fields still block Calculate |
| F28 | `features/workload/draft.test.ts` | drops the AI guess mark once the user edits that field | Edited values stop being "AI guess" |
| F29 | `features/workload/draft.test.ts` | rejects stored drafts with unknown inferred fields | Tampered localStorage is ignored |
| F30 | `lib/api.test.ts` | surfaces the server code and message so the page can fall back to the form | Intake errors keep their code |
| F31 | `lib/api.test.ts` | reads {code, message} error bodies | Error parsing |
| F32 | `pages/AuditPage.test.tsx` | fills the form from the AI intake, marks guesses, and can undo | Intake → review → undo flow |
| F33 | `pages/AuditPage.test.tsx` | keeps the manual form usable with a clear message when the AI is unavailable | Fallback when the AI is off or capped |
| F34 | `pages/AuditPage.test.tsx` | saves the report on the server so it gets a share link | Calculate stores the report id, URL and workload |
| F35 | `pages/AuditPage.test.tsx` | still shows results, without a share link, when saving is unavailable | Falls back to `/api/estimate` on 503 |
| F36 | `pages/ResultsPage.test.tsx` | offers a share link and an email form once the report is saved | Share box (copy, X link) and save form |
| F37 | `pages/ResultsPage.test.tsx` | says sharing is unavailable when the report could not be saved | No dead forms without a report id |
| F38 | `pages/ResultsPage.test.tsx` | lets a high-savings visitor request a Meterline call, sending the lead to the server | **Meterline CTA works:** posts `kind: meterline_call` with an empty honeypot and shows the confirmation |
| F39 | `pages/ResultsPage.test.tsx` | offers the price-drop signup when the setup is efficient, and validates the email first | **Price-drop signup** exists; invalid email sends nothing |
| F40 | `pages/ResultsPage.test.tsx` | shows the report link when the email could not be sent | Provider failure is explained in the UI |
| F41 | `pages/SharedReportPage.test.tsx` | shows the saved models, volumes and savings, with no lead form | Public page content |
| F42 | `pages/SharedReportPage.test.tsx` | says so when the report does not exist | Missing report |

## Checked on the live site, 19 Dec 2026

These are one-off measurements, not automated tests. Lighthouse used its default mobile settings, one run per page after the fixes.

| Page | Performance | Accessibility | Best Practices | SEO |
|---|---|---|---|---|
| `/` | 100 | 100 | 100 | 100 |
| `/audit` | 99 | 100 | 100 | 100 |
| `/results` | 97 | 100 | 100 | 100 |
| `/r/{id}` | 98 | 100 | 100 | 100 |

Performance varies between runs: an earlier `/audit` run scored 80 and the repeat scored 98.

- **axe-core**, at 320 and 375 px wide, on those four pages and the 404 page: no violations, and no page scrolls sideways.
- **Keyboard only**, on `/audit` and `/results`: every Tab stop has a name and a visible focus style, and arrow keys move between the quality options.

## Still to come

- An end-to-end browser test of the whole flow (calculate, share, open the link) is done by hand for now; see BUILD_LOG.md.
