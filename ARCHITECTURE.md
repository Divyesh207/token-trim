# Architecture

> Living document. Sections marked _planned_ describe the design we're building toward. They are updated to match the code as each phase lands. Built so far: deployment skeleton (Phase 1), pricing catalogue + cost engine (Phase 2), and the landing page, workload form and results dashboard (Phase 3).

## System diagram

```mermaid
flowchart LR
  U[Browser<br/>React + Vite + TS + Tailwind] -->|static assets| CDN[Vercel CDN<br/>frontend/dist]
  U -->|/api/*  /r/*  /og/*| F[Vercel Python function<br/>FastAPI]
  F --> E[Cost engine<br/>pure Python, no I/O]
  E --> C[(pricing.json + tiers.json<br/>versioned, source-cited)]
  F -->|planned| DB[(Neon Postgres)]
  F -->|planned: intake only| G[Groq API<br/>open-weight LLM]
  F -->|planned| M[Resend<br/>report email]
```

## Data flow

1. **Input** _(built)_. The visitor fills in workload lines manually; the plain-English box arrives in Phase 4. The form is validated in the browser with the same limits as the API. Its state is written to `localStorage` on every change, so it survives reloads.
2. **Intake, optional AI** _(Phase 4)_.
   - `POST /api/intake` runs the request through a per-IP rate limit, then an input length cap, then the daily spend cap, before calling Groq for JSON output.
   - The output is validated against a Pydantic schema.
   - Valid lines come back with a flag on each inferred field. The user reviews and edits them before anything is calculated.
   - Any failure returns a clear error, and the UI falls back to the manual form.
3. **Cost engine** _(built)_. `POST /api/estimate` validates the workload and runs `optimize_workload`. It is deterministic Python over the catalogue: no LLM and no storage.
4. **Results** _(built)_. The latest report is kept in `localStorage` and rendered at `/results`.
5. **Saved report** _(Phase 5)_. `POST /api/reports` stores a snapshot of the engine result plus `pricing_version`, so a shared link never changes when prices do.
6. **Lead capture and sharing** _(Phase 5)_. Email capture happens after results are shown. `/r/{slug}` is served as HTML with per-report Open Graph tags, and `/og/{slug}.png` is generated on the server.

## The cost engine (`backend/app/engine/`)

| Module | Responsibility |
|---|---|
| `types.py` | Pydantic input models (`WorkloadLine`, `Workload`) with range validation, plus the result types. |
| `catalog.py` | Loads and validates `pricing.json` and `tiers.json` at startup: band ordering, unknown providers, tier values. |
| `costing.py` | Pure per-request maths: list price, cached price, batch price, cache hit rate. |
| `optimizer.py` | Builds candidate plans, picks the cheapest one that's allowed, attributes savings to levers, and writes the explanations. |
| `assumptions.py` | Every tunable assumption in one place: 20% commitment, $1,000 / $50 thresholds, routing shares. |
| `pricing_doc.py` | Renders `PRICING_SOURCES.md` from the catalogue. A test fails if the doc is stale. |

### Lever order, and why nothing is double-counted

For each workload line, the engine first prices what the team pays **today**, then applies the levers in this order. Each lever is priced on the result of the one before it.

"Today" means list price, no deliberate caching and no batch, plus two discounts the team already gets without doing anything:

- **Automatic caching.** OpenAI, Gemini, DeepSeek and Groq cache repeated prefixes by default. That discount is already in the bill, so it's included in current spend and never claimed as a saving. Anthropic and Mistral need caching switched on, so for them it's a real lever.
- **DeepSeek off-peak hours.** DeepSeek bills half price outside 35 peak hours a week (weekdays 01:00–04:00 and 06:00–10:00 UTC). Traffic is assumed to be spread evenly, so about 79% of it already pays off-peak rates. Only moving deferrable traffic fully off-peak counts as the batch lever.

Announced price changes used in the catalogue (Gemini 3.8 and 3.6 Flash double on 1 Jan 2027) are shown as a warning on the line, so the higher "today" figure is never unexplained.

1. **Model choice: downgrade _or_ routing, never both.**
   - *Downgrade* moves all traffic to the cheapest model whose tier for this task meets the requirement, fits the context window, and is cheaper than today's spend before any caching or batch work. That keeps the model-choice saving from ever being negative.
   - *Routing* keeps the current model and sends an assumed share of easy requests to the cheapest model rated for the task.
   - They're alternatives: routing traffic away from a model we've just told you to leave would count the same requests twice. The engine evaluates keep, every possible switch, and the route plan, then picks whichever is cheapest after all the levers are applied. If a switch wins, the routing plan is still shown on the line as "also considered", with its cost, so the user can compare.
2. **Prompt caching**, priced on the *chosen* model's cache rates.
   - Caching savings on a model you're leaving aren't real, so they are never counted.
   - Prefix tokens are cached only if they meet the provider's minimum length.
   - Caching is skipped if, with write premiums and few hits, it would cost more.
3. **Batch / deferred pricing** on the share of requests that can wait, applied after caching.
   - Where the provider documents that caching and batch stack (Anthropic, OpenAI, Gemini, DeepSeek off-peak), a deferred request gets both.
   - Where they don't stack, or stacking isn't documented (Groq, Mistral), it gets whichever is cheaper.
4. **Meterline committed capacity**: a flat 20% off the remaining spend. This rate is set by the brief, not a real quote. It's reported separately, so the self-serve savings stand on their own.

The results verdict uses **self-serve savings only**: over $1,000/month shows the Meterline offer, under $50/month says the setup is already efficient. Meterline's own discount never pushes a team over the $1,000 line, because the brief frames Meterline as the way to "capture more" of savings the team already has.

Because each lever's saving is "cost before it − cost after it", the four lever savings add up exactly to current − optimised. A property test checks this on 400 random workloads across the real catalogue (`test_levers_never_double_count_on_real_catalogue`).

### Cache hit rate

A cache only pays off if the next request arrives before the cached prefix expires. TokenTrim assumes requests arrive at random times (a Poisson process) spread evenly over a 30-day month. Each hit refreshes the cache, so a request is a hit if the previous one came within the cache lifetime:

`hit rate = 1 − exp(−requests_per_minute × lifetime_minutes)`

Lifetimes come from provider docs: Anthropic 5 min, OpenAI 30 min for GPT-5.6+ (5 min assumed for older models), Groq 2 h. Where a provider gives a range or no number, we use the conservative end (Gemini 5 min, DeepSeek 60 min, Mistral 5 min).

With a 5-minute lifetime, 1,000 requests a month gives about an 11% hit rate, and 100,000 requests a month gives over 99%. That's why the engine estimates the hit rate from volume instead of assuming one.

### Recommendation rules

- Only *current* models with a sourced tier and a known context window are ever recommended. See [MODEL_TIERS.md](MODEL_TIERS.md).
- A candidate must fit `input + output` tokens in its context window, and its output limit when that's known.
- The top three options are the eligible models ranked by optimised monthly cost. Ties go to the user's current provider, because that's the easier migration. The recommended switch is always option #1.
- Every reason and trade-off sentence is a deterministic template. The LLM never writes recommendations.

## The frontend (`frontend/src/`)

| Path | Responsibility |
|---|---|
| `pages/` | `LandingPage` (in the main bundle); `AuditPage`, `ResultsPage` and `NotFoundPage` are lazy-loaded with `React.lazy`, so the landing page stays light for Lighthouse. |
| `features/workload/` | Form model (`draft.ts`: string-backed fields, validation mirroring the API, the brief's example), `LineEditor`, and the `useWorkloadDraft` autosave hook. |
| `features/results/` | Lever chart (one stacked bar plus an accessible table), per-line cards with the top-3 alternatives, and the verdict banners (Meterline above $1,000/month, "already efficient" below $50). |
| `lib/` | Typed API client with timeouts and readable errors, `localStorage` helpers that ignore corrupt data, formatting, and TypeScript mirrors of the API types. |
| `components/` | Layout (skip link, header, footer), small UI primitives, scroll handling. |

Design choices:
- **No component or chart library.** Tailwind plus one hand-built SVG/CSS bar keeps the JS small: 87 KB gzipped for the landing page, about 4 KB more each for the form and results.
- **The chart is a stacked bar of today's spend**, split into what's still spent and what each lever removes. It has a real `<table>` beside it, so screen readers get the same numbers.
- **Number fields are text inputs with `inputMode="numeric"`**, so "40,000" with a comma is accepted and validated, rather than relying on browser-specific `type="number"` behaviour.

## Why this stack

- **React + Vite + TypeScript + Tailwind.**
  - The app is one interactive form plus a results page.
  - The only thing that needs server rendering is share-link meta tags, which FastAPI handles on a single route.
  - Vite keeps the bundle small for the Lighthouse mobile target, and TypeScript catches mismatches between the form and the API.
- **FastAPI + Pydantic (Python).**
  - The cost engine is arithmetic over typed records.
  - The same Pydantic schemas validate user input and LLM output.
  - The engine is pure functions, which are simple to test with pytest.
  - Trade-off: every recalculation is an API round trip (~100 ms) rather than running in the browser.
- **One Vercel project.** The static frontend and the Python function share one origin: no CORS, one deploy, and no sleeping free-tier server.
- **Neon Postgres** _(Phase 4/5)_. Free tier with serverless-friendly pooled connections, and real SQL for reports, leads, rate limits and the LLM spend ledger.
- **Groq** _(Phase 4)_. Free tier and fast. Groq's Llama models are Enterprise-only ("Contact Sales"), so the intake will most likely use an open-weight gpt-oss model on Groq. To be confirmed with a free-tier key in Phase 4.
- **Prices in versioned JSON, not the database.** They get code review, a cited source per row and CI tests. Each stored report records `pricing_version`.

## Bounding LLM cost and latency _(planned, Phase 4)_

Per-IP rate limit, a maximum input length, a capped `max_tokens`, a request timeout, and a daily spend cap computed from logged token usage. When the cap is hit, the intake endpoint refuses and the UI sends users to the manual form.

## Scaling to 10,000 reports a day

_To be written once the storage layer exists (Phase 5)._
