# TokenTrim

TokenTrim is a free LLM API cost optimizer. An engineer or founder describes their LLM workload (in a form or in plain English) and gets a cost breakdown: what they spend today, which cheaper models meet their quality bar, which pricing levers (prompt caching, batch, routing) they're missing, and their potential monthly and annual savings. Every price is cited to the provider's official pricing page.

Built for the Credex Web Development Internship, Round 1 (the brief's fictional client is **Meterline**, which sells committed-use LLM capacity).

> **Status (2026-12-16):** Phase 1 — repository, tooling, CI and deployment skeleton. The cost optimizer itself is not built yet. This README is updated as each phase lands.

- **Live URL:** https://token-trim-woad.vercel.app (Phase 1 placeholder page + `/api/health`)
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

_Five trade-offs with reasons — written as they are made during the week._

## Project documents

[ARCHITECTURE](ARCHITECTURE.md) · [BUILD_LOG](BUILD_LOG.md) · [TESTS](TESTS.md) · [PRICING_SOURCES](PRICING_SOURCES.md) · [MODEL_TIERS](MODEL_TIERS.md) · [PROMPTS](PROMPTS.md) · [GTM](GTM.md) · [UNIT_ECONOMICS](UNIT_ECONOMICS.md) · [CUSTOMER_CONVERSATIONS](CUSTOMER_CONVERSATIONS.md) · [LANDING_COPY](LANDING_COPY.md) · [METRICS](METRICS.md) · [RETRO](RETRO.md)
