# Architecture

> Living document. Sections marked _planned_ describe the design we are building toward; they are updated to match the code as each phase lands.

## System diagram

```mermaid
flowchart LR
  U[Browser<br/>React + Vite + TS + Tailwind] -->|static assets| CDN[Vercel CDN<br/>frontend/dist]
  U -->|/api/*  /r/*  /og/*| F[Vercel Python function<br/>FastAPI]
  F -->|planned| DB[(Neon Postgres)]
  F -->|planned: intake only| G[Groq API<br/>Llama]
  F -->|planned| E[Resend<br/>report email]
```

## Data flow (planned)

1. **Input.** The visitor fills workload lines manually, or types a plain-English description. Form state is kept in `localStorage` so it survives reloads.
2. **Intake (optional AI).** `POST /api/intake` → per-IP rate limit → input length cap → daily spend cap → Groq (JSON output) → Pydantic schema validation. Valid lines come back with an `inferred` flag per field; the user reviews and edits them before anything is calculated. Any failure returns a clear error and the UI falls back to the manual form.
3. **Cost engine (deterministic, no AI).** `POST /api/reports` runs pure Python functions over a versioned, source-cited pricing catalogue and stores a snapshot of the result.
4. **Results.** The report page reads the stored snapshot, so a shared link does not change when prices change.
5. **Lead capture.** After the results are shown, the visitor may enter an email; the lead is stored and a transactional email links to the report.
6. **Sharing.** `/r/{slug}` is served as HTML with per-report Open Graph and Twitter tags; `/og/{slug}.png` is generated on the server.

## Why this stack

- **React + Vite + TypeScript + Tailwind.** The app is one interactive form plus a results page; it needs no server rendering except for share-link meta tags, which FastAPI handles on a single route. Vite keeps the bundle small for the Lighthouse mobile target. TypeScript catches shape mismatches between the form and the API.
- **FastAPI + Pydantic (Python).** The cost engine is arithmetic over typed records; Pydantic validates both user input and LLM output with the same schemas, and the engine stays pure functions that are easy to test with pytest.
- **One Vercel project.** Static frontend and Python function share one origin: no CORS, one deploy, no sleeping free-tier server.
- **Neon Postgres.** Free tier, serverless-friendly pooled connections, real SQL for reports, leads, rate limits and the LLM spend ledger.
- **Groq + open-weight Llama.** Free tier, fast; used only to turn text into structured lines.

## Bounding LLM cost and latency (planned)

Per-IP rate limit, maximum input length, capped `max_tokens`, request timeout, and a daily spend cap computed from logged token usage. When the cap is hit the intake endpoint refuses and the UI routes users to the manual form.

## Scaling to 10,000 reports a day

_To be written._
