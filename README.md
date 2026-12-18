# TokenTrim

TokenTrim is a free LLM API cost optimizer. An engineer or founder describes their LLM workload (in a form or in plain English) and gets a cost breakdown: what they spend today, which cheaper models meet their quality bar, which pricing levers (prompt caching, batch, routing) they're missing, and their potential monthly and annual savings. Every price is cited to the provider's official pricing page.

Built for the Credex Web Development Internship, Round 1 (the brief's fictional client is **Meterline**, which sells committed-use LLM capacity).

> **Status (2026-12-18):** Phases 1–5 done, so all six MVP features are built:
> - source-cited pricing catalogue (6 providers, 36 models) and the deterministic cost engine
> - the web app: landing page, multi-line workload form that survives reloads, results dashboard
> - the plain-English AI intake (Groq gpt-oss-120b, schema-validated, with per-IP rate limits and a hard daily spend cap)
> - saved reports in Neon with a public link (`/r/{id}`), a generated preview image and X card tags; email capture for the report, a Meterline call request and price-drop alerts, with a provider-agnostic email layer (SMTP via a free Gmail account, and Resend for when a domain is verified)
>
> Still to come: screenshots, the demo video and the remaining written documents.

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

# Frontend (http://localhost:5173, proxies /api, /r and /og to the backend)
cd frontend
npm install
npm run dev
```

### API

- `GET /api/models`: the model catalogue with list prices
- `POST /api/estimate`: run the cost engine on `{ "lines": [ ... ] }`
- `POST /api/reports`: run the engine on a workload and save the result; returns the report's public id and URL. Rate-limited (20 a minute, 300 a day per IP)
- `GET /api/reports/{id}`: the public version of a saved report (no email or company)
- `POST /api/leads`: email capture for a saved report (`kind`: `save_report`, `meterline_call` or `price_alert`), with optional company, role and spend band. Rate-limited; sends the confirmation email
- `GET /r/{id}`: the share page, served with Open Graph and X card tags; `GET /og/{id}.png`: its 1200×630 preview image
- `POST /api/intake`: turn `{ "description": "..." }` (15–2,000 characters) into form lines for review. It's the only endpoint that calls an LLM, and it's rate-limited and spend-capped. It needs `GROQ_API_KEY`; locally, limits are kept in memory, and in production without `DATABASE_URL` it's switched off. See [ARCHITECTURE.md](ARCHITECTURE.md#ai-intake-and-abuse-protection).

Interactive docs are at `http://127.0.0.1:8000/api/docs` when running locally.

After changing `backend/app/data/pricing.json`, regenerate the pricing doc with `cd backend && uv run python scripts/gen_pricing_sources.py`.

### Checks (the same ones CI runs)

```bash
cd backend  && uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
cd frontend && npm run lint && npm run typecheck && npm test && npm run build
```

If `uv` fails with `invalid peer certificate: UnknownIssuer` (antivirus or proxy TLS inspection), set `UV_SYSTEM_CERTS=1`. For the same reason, set `HTTP_SYSTEM_CERTS=true` if the intake can't reach Groq locally.

### Environment variables

See [`backend/.env.example`](backend/.env.example). In production they are set in Vercel project settings; none are committed.

| Variable | Purpose |
|---|---|
| `APP_ENV` | `development` / `production` (production hides the API docs) |
| `PUBLIC_BASE_URL` | Absolute site URL, used in share links and OG tags |
| `DATABASE_URL` | Neon Postgres pooled connection string (rate limits, the LLM spend ledger, saved reports and leads). `TOKEN_TRIM_DATABASE_URL`, the name Vercel's Neon integration gives it with this project's prefix, also works. Without it, production switches the AI intake and report saving off (results still work) |
| `GROQ_API_KEY` | Groq key for the plain-English intake |
| `AI_INTAKE_ENABLED` | `false` switches the AI intake off without a deploy; the form keeps working |
| `HTTP_SYSTEM_CERTS` | `true` to verify TLS against the OS certificate store (local machines behind TLS inspection) |
| `EMAIL_PROVIDER` | `smtp` (default), `resend` or `none`. Without credentials for the chosen provider, leads are stored and no email is sent |
| `SMTP_HOST`, `SMTP_PORT` | SMTP server, default `smtp.gmail.com` and `465` (implicit TLS; `587` uses STARTTLS) |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | The sending Gmail address and its [app password](https://support.google.com/accounts/answer/185833) (needs 2-Step Verification). Use a dedicated account |
| `RESEND_API_KEY` | Resend key, for `EMAIL_PROVIDER=resend` once a domain is verified |
| `EMAIL_FROM` | Optional sender. Empty means `TokenTrim <SMTP_USERNAME>` for SMTP, or `onboarding@resend.dev` for Resend |
| `EMAIL_DAILY_CAP` | Emails sent per day before sending pauses (default 80, well under Gmail's ~500/day) |
| `IP_HASH_SALT` | Salt for hashing visitor IPs before storage |
| `LLM_DAILY_CAP_USD` | Hard daily cap on LLM spend in USD, default 1, maximum 5 |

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
6. **Email goes through a free Gmail account over SMTP, not Resend.**
   - The brief names Resend, Postmark and SES. All three only deliver to your own address until you verify a domain you own, and this project has no paid domain, so they would only ever email me.
   - Gmail with an app password delivers to anyone, costs nothing and needs no new dependency (Python's `smtplib`). The costs: the sender is a `@gmail.com` address, Gmail caps a personal account at about 500 emails a day, and it's not built for bulk mail. The code sits behind an `EmailSender` interface, so moving to Resend once a domain exists is one environment variable.
7. **Reports and contact details live in separate tables.**
   - A saved report holds only the workload and the engine's result, so the public page is built without ever reading an email or company name. Free-text labels are still scrubbed of any company named on the report's leads.
   - The cost is one extra query on public reads. The page also saves every calculated report, not only emailed ones, so every result has a link to share; rows are small JSON and a per-IP limit caps them.

## Project documents

[ARCHITECTURE](ARCHITECTURE.md) · [BUILD_LOG](BUILD_LOG.md) · [TESTS](TESTS.md) · [PRICING_SOURCES](PRICING_SOURCES.md) · [MODEL_TIERS](MODEL_TIERS.md) · [PROMPTS](PROMPTS.md) · [GTM](GTM.md) · [UNIT_ECONOMICS](UNIT_ECONOMICS.md) · [CUSTOMER_CONVERSATIONS](CUSTOMER_CONVERSATIONS.md) · [LANDING_COPY](LANDING_COPY.md) · [METRICS](METRICS.md) · [RETRO](RETRO.md)
