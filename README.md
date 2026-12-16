# TokenTrim

TokenTrim is a free LLM API cost optimizer. An engineer or founder describes their LLM workload (in a form or in plain English) and gets a cost breakdown: what they spend today, which cheaper models meet their quality bar, which pricing levers (prompt caching, batch, routing) they're missing, and their potential monthly and annual savings. Every price is cited to the provider's official pricing page.

Built for the Credex Web Development Internship, Round 1 (the brief's fictional client is **Meterline**, which sells committed-use LLM capacity).

> **Status (2026-12-16):** Phases 1–3 done: source-cited pricing catalogue (6 providers, 36 models), the deterministic cost engine, and the web app (landing page, multi-line workload form that survives reloads, results dashboard). Still to come: plain-English AI intake (Phase 4), and saved/shareable reports with email capture (Phase 5). This README is updated as each phase lands.

- **Live URL:** https://token-trim-woad.vercel.app
- **Demo video:** _not recorded yet_
- **Screenshots:** _added in Phase 6_ (`docs/screenshots/`)

## Quick start

Requirements: Node 24+, Python 3.12, [uv](https://docs.astral.sh/uv/).

```bash
# Backend (http://127.0.0.1:8000)
cd backend
cp .env.example .env
uv sync
uv run uvicorn app.main:app --reload --port 8000

# Frontend (http://localhost:5173, proxies /api to the backend)
cd frontend
npm install
npm run dev
```

### API (Phase 2)

- `GET /api/models`: the model catalogue with list prices
- `POST /api/estimate`: run the cost engine on `{ "lines": [ ... ] }`. Interactive docs are at `http://127.0.0.1:8000/api/docs` when running locally.

After changing `backend/app/data/pricing.json`, regenerate the pricing doc with `cd backend && uv run python scripts/gen_pricing_sources.py`.

### Checks (the same ones CI runs)

```bash
cd backend  && uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
cd frontend && npm run lint && npm run typecheck && npm test && npm run build
```

If `uv` fails with `invalid peer certificate: UnknownIssuer` (antivirus or proxy TLS inspection), set `UV_SYSTEM_CERTS=1`.

### Environment variables

See [`backend/.env.example`](backend/.env.example). In production they are set in Vercel project settings; none are committed.

| Variable | Purpose |
|---|---|
| `APP_ENV` | `development` / `production` (production hides the API docs) |
| `PUBLIC_BASE_URL` | Absolute site URL, used in share links and OG tags |
| `DATABASE_URL` | Neon Postgres pooled connection string |
| `GROQ_API_KEY` | Groq key for the plain-English intake |
| `RESEND_API_KEY` | Resend key for the report email |
| `IP_HASH_SALT` | Salt for hashing visitor IPs before storage |
| `LLM_DAILY_CAP_USD` | Hard daily cap on estimated LLM spend (≤ 5) |

### Deploy

The repo deploys to Vercel as one project: the Vite build is served statically from `frontend/dist`, and `api/index.py` runs the FastAPI app as a Python function. Routing is in [`vercel.json`](vercel.json).

## Decisions

Trade-offs, recorded as they're made. The README will keep the five strongest at submission.

1. **Prices live in versioned JSON in the repo, not in the database.**
   - Every price gets code review, a cited URL and CI checks, and PRICING_SOURCES.md is generated from the same file.
   - The cost is that a price change needs a deploy. That's acceptable when prices change a few times a month, and stored reports record which `pricing_version` they used.
2. **Downgrade and routing are alternatives, not stacked.**
   - Routing an "easy share" away from a model we've already told you to drop would count the same requests twice.
   - The engine prices keep / switch / route in full and picks the cheapest, rather than adding up separate lever estimates.
3. **The cache hit rate is estimated from request volume, not assumed.**
   - A flat "80% hit rate" would invent savings for low-traffic workloads, especially with providers that charge a cache-write premium.
   - The engine treats arrivals as random over a 30-day month and declines caching when it would cost more.
4. **We'd rather miss a saving than recommend a model we can't defend.**
   - Cheap models with no benchmark score on the sources we used (Ministral 3, gpt-oss-20b) can be entered as your current model, but are never recommended.
5. **Announced price changes inside the launch window are applied now.**
   - Gemini 3.8 Flash doubles on 1 Jan 2027, and Gemini 4 cache writes start costing extra on 12 Jan 2027. A report someone reads in January would be wrong otherwise.

## Project documents

[ARCHITECTURE](ARCHITECTURE.md) · [BUILD_LOG](BUILD_LOG.md) · [TESTS](TESTS.md) · [PRICING_SOURCES](PRICING_SOURCES.md) · [MODEL_TIERS](MODEL_TIERS.md) · [PROMPTS](PROMPTS.md) · [GTM](GTM.md) · [UNIT_ECONOMICS](UNIT_ECONOMICS.md) · [CUSTOMER_CONVERSATIONS](CUSTOMER_CONVERSATIONS.md) · [LANDING_COPY](LANDING_COPY.md) · [METRICS](METRICS.md) · [RETRO](RETRO.md)
