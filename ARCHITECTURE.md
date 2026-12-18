# Architecture

> Living document. Sections marked _planned_ describe the design we're building toward. They are updated to match the code as each phase lands. Built so far: deployment skeleton (Phase 1), pricing catalogue + cost engine (Phase 2), the landing page, workload form and results dashboard (Phase 3), the plain-English AI intake with rate limits and a daily spend cap (Phase 4), and saved, shareable reports with lead capture and email (Phase 5).

## System diagram

```mermaid
flowchart LR
  U[Browser<br/>React + Vite + TS + Tailwind] -->|static assets| CDN[Vercel CDN<br/>frontend/dist]
  U -->|/api/*  /r/*  /og/*| F[Vercel Python function<br/>FastAPI]
  F --> E[Cost engine<br/>pure Python, no I/O]
  E --> C[(pricing.json + tiers.json<br/>versioned, source-cited)]
  F -->|rate limits, spend ledger,<br/>reports, leads| DB[(Neon Postgres)]
  F -->|intake only| G[Groq API<br/>gpt-oss-120b]
  F -->|lead confirmations| M[Gmail SMTP<br/>behind an EmailSender interface]
```

## Data flow

1. **Input** _(built)_. The visitor describes the workload in plain English, fills in lines by hand, or both. The form is validated in the browser with the same limits as the API. Its state is written to `localStorage` on every change, so it survives reloads.
2. **Intake, optional AI** _(built)_.
   - `POST /api/intake` checks the input length, then a per-IP rate limit, then reserves the call's worst-case cost against the daily spend cap, before calling Groq for strict JSON output.
   - The output is validated in code against a Pydantic schema, the catalogue and the engine's limits.
   - Valid lines come back with a flag on each inferred field. The user reviews and edits them in the normal form before anything is calculated.
   - Any failure returns `{code, message}`, and the UI keeps the manual form with that message. See [AI intake and abuse protection](#ai-intake-and-abuse-protection).
3. **Cost engine and saved report** _(built)_. "Calculate" calls `POST /api/reports`, which validates the workload, runs `optimize_workload` on the server (numbers from the browser are never trusted), and stores the workload, the full result and its `pricing_version` under a random 11-character id. A shared link never changes when prices do. If saving is unavailable (no database, or the visitor hit the rate limit), the page falls back to `POST /api/estimate`, which calculates without storing, and the results show without a share link.
4. **Results** _(built)_. The latest report and its id are kept in `localStorage` and rendered at `/results`.
5. **Lead capture** _(built)_. Only after results are shown: "Email me this report" on every report, "Request a call with Meterline" above $1,000/month of savings, and "Tell me when prices drop" below $50/month. All three post to `POST /api/leads`. See [Saved reports, sharing and leads](#saved-reports-sharing-and-leads).
6. **Sharing** _(built)_. `/r/{id}` is served by the API as the app's `index.html` with per-report title, description, Open Graph and X card tags, and `/og/{id}.png` is drawn on the server. The app then loads `GET /api/reports/{id}`, the public version, and renders it read-only with a "run your own audit" call to action.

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
| `pages/` | `LandingPage` (in the main bundle); `AuditPage`, `ResultsPage`, `SharedReportPage` (`/r/:id`) and `NotFoundPage` are lazy-loaded with `React.lazy`, so the landing page stays light for Lighthouse. |
| `features/workload/` | Form model (`draft.ts`: string-backed fields, validation mirroring the API, the brief's example), `LineEditor`, and the `useWorkloadDraft` autosave hook. |
| `features/results/` | Lever chart (one stacked bar plus an accessible table), per-line cards with the top-3 alternatives, and the verdict banners (Meterline above $1,000/month, "already efficient" below $50). |
| `features/report/` | `ReportView` (shared by the owner's results and the public page), `LeadForm` (email, optional company, role and spend band, plus a honeypot), `ShareBox` (copy link, post on X, LinkedIn) and the workload table. |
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
- **Neon Postgres.** Free tier with serverless-friendly pooled connections, and real SQL for rate limits and the LLM spend ledger now, reports and leads. Accessed with `psycopg` 3 and plain SQL: four tables don't need an ORM.
- **Groq.** Free tier and fast. Groq's Llama models are Enterprise-only ("Contact Sales"), and the free key we tested on 17 Dec lists no Llama chat model, so the intake uses `openai/gpt-oss-120b`, an open-weight model with strict JSON-schema output.
- **Prices in versioned JSON, not the database.** They get code review, a cited source per row and CI tests. Each stored report records `pricing_version`.

## AI intake and abuse protection

Code: [`backend/app/api/routes/intake.py`](backend/app/api/routes/intake.py), [`backend/app/intake/`](backend/app/intake/), [`backend/app/core/`](backend/app/core/). The prompt and schema are in [PROMPTS.md](PROMPTS.md).

Checks run in this order, cheapest first, so a rejected request never reaches the LLM:

| # | Check | Limit | When it trips |
|---|---|---|---|
| 1 | Input length | 15–2,000 characters (also `maxLength` in the browser) | `422`, with the field error |
| 2 | AI switched on | `GROQ_API_KEY` set, `AI_INTAKE_ENABLED` true, and in production a database and a non-placeholder `IP_HASH_SALT` | `503 ai_unavailable` |
| 3 | Per-IP rate limit | 5 a minute and 30 a day | `429 rate_limited` with `Retry-After` |
| 4 | Daily spend cap | `LLM_DAILY_CAP_USD`, default $1, hard maximum $5 in config validation | `503 daily_cap_reached` |
| 5 | Call bounds | `max_completion_tokens` 3,000, 15 s timeout, `reasoning_effort` low | `502 ai_failed` |
| 6 | Output validation | Schema, catalogue ids, engine limits | `502 ai_invalid_output`, or the bad field emptied for the user |

**Rate limits** are fixed windows keyed on a salted SHA-256 of the client IP (`IP_HASH_SALT`), so raw IPs are never stored. On Vercel the IP comes from `x-forwarded-for`, which the platform sets itself.

**The spend cap** is a ledger with one row per UTC day:

1. Before calling Groq, the request reserves its worst-case cost: prompt size at a pessimistic 3 characters per token, plus the full 3,000 output tokens, at gpt-oss-120b's list price from the same catalogue the engine cites. That's about $0.003.
2. One atomic `INSERT … ON CONFLICT DO UPDATE … WHERE committed + amount <= cap` either takes the reservation or refuses it. Concurrent requests on different serverless instances can't overshoot the cap.
3. After the call, the ledger is corrected to the real cost from Groq's reported token usage (about $0.001 in testing).
4. If the call failed before Groq could have billed (connection refused, 429, 5xx), the reservation is released. After a timeout or a schema rejection Groq may have billed, so it's kept. The ledger only ever over-estimates spend.

**When the cap is hit,** the endpoint refuses before calling Groq, and the page says the plain-English box is off until 00:00 UTC and that the form works the same without it. Nothing else changes: the form, the engine and results don't use the LLM. At about $0.001 a call, the $1 default allows roughly 1,000 intakes a day. Groq's free tier has its own limits (the key reported 8,000 tokens a minute), and hitting them shows the same fallback message.

**Fail closed.** Limits only mean something if every serverless instance shares them, so they live in Postgres. Local development and tests use an in-memory store. In production without `DATABASE_URL`, the intake is switched off rather than run without a cap.

Tables, created on first use:

```sql
rate_limit_counters (bucket text PRIMARY KEY, hits integer, expires_at timestamptz)
llm_spend_daily     (day date PRIMARY KEY, committed_usd numeric(12,6), calls integer, updated_at timestamptz)
```

**Verified live on 17 Dec 2026** against Neon: the 6th request in a minute got `429`, Groq's own per-minute limit produced the fallback message, and the ledger recorded the real cost of each call (see TESTS.md).

**What the LLM can't do:** it sees no prices and its output has no field for a cost. It can only propose form values, each validated and shown to the user, with inferred ones marked, before anything is calculated.

## Saved reports, sharing and leads

Code: [`backend/app/api/routes/reports.py`](backend/app/api/routes/reports.py), [`backend/app/reports/`](backend/app/reports/), [`backend/app/mailer/`](backend/app/mailer/), [`frontend/src/features/report/`](frontend/src/features/report/).

Tables, created on first use next to the two above:

```sql
reports (id text PRIMARY KEY, created_at, pricing_version, tiers_version,
         workload jsonb, result jsonb, current_monthly, monthly_savings, verdict,
         creator_key)   -- salted IP hash, for rate limits only
leads   (id bigserial PRIMARY KEY, created_at, report_id REFERENCES reports,
         kind ('save_report' | 'meterline_call' | 'price_alert'),
         email, company, role, spend_band, client_key, email_status,
         UNIQUE (report_id, kind, email))
```

**Ids** are 8 random bytes from `secrets.token_urlsafe` (11 URL-safe characters, 64 bits), so reports can't be guessed or listed. Inserts retry on the (practically impossible) collision. Anything that isn't shaped like an id gets a 404 without a database query.

**Privacy of the public version.** Contact details are only ever in `leads`. The public endpoint and share page are built from `reports` alone, plus one more step: line labels are free text, so any company named on the report's leads, and anything shaped like an email address, is replaced with `[company]` or `[email]` before the report leaves the server. Models, volumes and savings are shown, as the brief asks.

**Share page and preview image.**
- Crawlers don't run JavaScript, so `/r/{id}` is rendered by FastAPI. It fetches the site's own built `index.html` (from our own origin only, cached for 10 minutes per instance), replaces the title and description, and adds `og:*` and `twitter:card=summary_large_image` tags. People get the normal app from the same HTML. If `index.html` can't be fetched, a minimal page with the same tags and a link is returned.
- `/og/{id}.png` is a 1200×630 PNG drawn with Pillow and its bundled font: the savings per month and per year, the share of today's spend, and the models. An "already efficient" report gets its own wording rather than "$0". A saved report never changes, so the image is cached as immutable at the CDN.

**Lead-form abuse protection**, in order:

| # | Check | Limit | When it trips |
|---|---|---|---|
| 1 | Schema | Email shape and ≤254 characters, company ≤100, role and spend band from fixed lists, no unknown fields | `422` |
| 2 | Honeypot | A `website` field hidden from people and screen readers | Looks like success; nothing stored or sent |
| 3 | Per-IP rate limit | 5 a minute, 20 a day (same salted-hash counters as the intake) | `429 rate_limited` with `Retry-After` |
| 4 | Report exists | Valid id that is in `reports` | `404 report_not_found` |
| 5 | One per purpose | `UNIQUE (report_id, kind, email)` | Stored once; no second email |
| 6 | Per-recipient cap | 3 emails a day to any one address | Lead stored, `email_status = limited` |
| 7 | Daily email cap | `EMAIL_DAILY_CAP`, default 80, well under Gmail's ~500/day | Lead stored, `email_status = limited` |

The per-recipient cap matters because the form sends email to whatever address is typed: without it, the form could be used to flood someone else's inbox. Report creation has its own per-IP limit (20 a minute, 300 a day), and each workload is capped at 20 lines by the schema.

**Email.** Routes depend on an `EmailSender` interface (`send(message)`, raising `EmailError`), chosen with `EMAIL_PROVIDER`. Two implementations exist: `SmtpSender` (the default, used in production with a Gmail app password) and `ResendSender`. Adding Postmark or SES is one class. The lead is stored before sending, and a provider failure never loses it: the response says the email couldn't be sent, and the page shows the report link instead. Each lead records `email_status` (`sent`, `failed`, `limited`, `not_configured`, `skipped`).

Why SMTP and not an email API: Resend, Postmark and SES (the brief's suggestions) all deliver only to the account owner's own address until a domain is verified, and this project has no paid domain. A dedicated Gmail account with 2-Step Verification and an app password sends to anyone for free, over implicit TLS on port 465, with Python's built-in `smtplib`. Gmail signs the mail with DKIM for `gmail.com`, so it passes the checks Gmail and Outlook apply to senders. Limits: about 500 emails a day, a `@gmail.com` sender, and Google can pause an account that looks like bulk mail; the daily cap of 80 and the per-recipient cap keep well clear of that. The app password lives only in Vercel's encrypted environment variables.

**What the Meterline and price-drop buttons do.** Both store a lead tagged with its purpose and send a confirmation. Meterline is fictional, so a "call request" is a stored lead for its sales team, not a calendar booking. Sending actual price-drop alerts is the brief's bonus feature and isn't built; the signups are stored so it can be added.

## Scaling to 10,000 reports a day

10,000 reports a day is about 7 a minute on average, perhaps 100 a minute at a launch-day peak. The engine is pure Python and takes a few milliseconds, so compute isn't the limit. What would need changing:

1. **Database connections.** Each request opens a new Postgres connection (about 50–100 ms to Neon) and the rate limit adds another round trip. At this volume, use Neon's pooled endpoint (PgBouncer) everywhere, keep one connection per warm function instance, and combine the rate-limit hit and the insert into one transaction.
2. **Storage.** A report row is 5–20 KB of JSON, so 10,000 a day is up to 200 MB a day, about 6 GB a month: past Neon's free tier within days. Options: store only the workload and `pricing_version` and recompute the result on read (the engine is deterministic for a pinned catalogue version, which means keeping old catalogue versions); compress `result`; or expire reports nobody has opened in 90 days.
3. **Share traffic.** A popular report could be opened thousands of times. The OG image and the `/r/{id}` HTML are already cached at the CDN (immutable and one hour), so repeat views don't reach the function. `GET /api/reports/{id}` is `no-store` because of label redaction, and would move to a short CDN cache once redaction is applied at write time.
4. **Rate-limit counters** are one row per IP per window, so tens of thousands of rows a day; the 2% housekeeping delete keeps that bounded. At much higher volume they'd move to Redis (Upstash) with TTLs.
5. **Email.** At 10,000 reports a day, even a 5% email rate is 500 emails a day: Gmail's daily ceiling, and not what a personal account is for. That's the first paid service needed: a domain (about $10 a year) with SPF, DKIM and DMARC records, then Resend or SES. The code already supports Resend; it's an environment variable change.
6. **LLM intake.** If half of reports used the plain-English box, that's about 5,000 calls a day at about $0.001 each: about $5 a day, which is the brief's maximum. The cap would need raising deliberately, with a paid Groq tier, since the free tier's per-minute limit is already the bottleneck at about 4 calls a minute.
