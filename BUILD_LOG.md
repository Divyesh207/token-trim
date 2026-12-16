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
**Shipped today:** Read the brief end to end and wrote a requirement checklist. Picked the name TokenTrim and the stack (React/Vite/TS/Tailwind, FastAPI, Neon Postgres, Groq Llama, Vercel). Created the GitHub repo and set up the monorepo: Vite + React + strict TypeScript + Tailwind frontend with oxlint and Vitest; FastAPI backend managed with uv, with ruff, strict mypy and pytest; a `/api/health` endpoint; a Vercel config that serves the static build and runs FastAPI as a Python function; and a GitHub Actions workflow running lint, type-check, tests and build for both halves.
**Learned:** A Vite single-page app can't give each shared report its own link preview, because link crawlers don't run JavaScript, so `/r/{slug}` has to be rendered by the server. Resend, Postmark and SES all need a verified domain before they will email arbitrary addresses. `uv` failed with `invalid peer certificate: UnknownIssuer` on this machine; `UV_SYSTEM_CERTS=1` makes it use the Windows certificate store.
**Stuck on:** Vercel's importer auto-detected the repo as a multi-service project and offered to deploy backend and frontend separately; switching the preset to "Other" let our own `vercel.json` deploy both as one project. First deployment is live at https://token-trim-woad.vercel.app with `/api/health` responding.
**Tomorrow:** Verify current prices for all six providers from official pages, build the pricing catalogue and model tiers, and write the cost engine with tests.
