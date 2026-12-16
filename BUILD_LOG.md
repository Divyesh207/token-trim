# Build log

One entry per day of the 6-day window, in the format the brief requires. Entries are written on the day they describe.

## Day 1 — 2026-12-15
**Hours worked:** _(to be filled in by Divyesh — honest account of 15 Dec)_
**Shipped today:** _(to be filled in)_
**Learned:** _(to be filled in)_
**Stuck on:** _(to be filled in)_
**Tomorrow:** _(to be filled in)_

## Day 2 — 2026-12-16
**Hours worked:** _(to be filled in)_
**Shipped today:** Read the brief end to end and wrote a requirement checklist. Picked the name TokenTrim and the stack (React/Vite/TS/Tailwind, FastAPI, Neon Postgres, Groq Llama, Vercel). Created the GitHub repo and set up the monorepo: Vite + React + strict TypeScript + Tailwind frontend with oxlint and Vitest; FastAPI backend managed with uv, with ruff, strict mypy and pytest; a `/api/health` endpoint; a Vercel config that serves the static build and runs FastAPI as a Python function; and a GitHub Actions workflow running lint, type-check, tests and build for both halves. Later the same day: read the official pricing pages of all six providers and built a versioned, source-cited pricing catalogue (36 models) plus quality tiers per task type backed by Artificial Analysis and Arena leaderboards; wrote the deterministic cost engine (downgrade or routing → caching → batch → 20% commitment) with `/api/models` and `/api/estimate`, 42 backend test results including a property test that levers never double-count, and a generator that keeps PRICING_SOURCES.md in sync with the engine's data.
**Learned:** A Vite single-page app can't give each shared report its own link preview, because link crawlers don't run JavaScript, so `/r/{slug}` has to be rendered by the server. Resend, Postmark and SES all need a verified domain before they will email arbitrary addresses. `uv` failed with `invalid peer certificate: UnknownIssuer` on this machine; `UV_SYSTEM_CERTS=1` makes it use the Windows certificate store. Groq lists its Llama models as Enterprise "Contact Sales" with no public price, so the open-weight models we can cite are gpt-oss-120b/20b. Pricing pages hide traps: Gemini 3.8 Flash doubles in price on 1 Jan 2027, Mistral's FAQ and docs disagree on Mistral Large's price, and DeepSeek has no Batch API but halves prices off-peak. A cache-write premium means caching can cost more than it saves at low traffic, so the engine estimates hit rate from request volume.
**Stuck on:** Placing models in quality tiers without making it up: some cheap models (Ministral 3, gpt-oss-20b) have no score on the leaderboards we used, so they are accepted as inputs but never recommended. Earlier: Vercel's importer auto-detected the repo as a multi-service project and offered to deploy backend and frontend separately; switching the preset to "Other" let our own `vercel.json` deploy both as one project. First deployment is live at https://token-trim-woad.vercel.app with `/api/health` responding.
**Tomorrow:** Phase 3: landing page, workload form with localStorage persistence, and the results dashboard (headline numbers, per-line breakdown, top-3 comparison, lever chart) on top of `/api/estimate`.
