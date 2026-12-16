# Build log

One entry per day of the 6-day window, in the format the brief requires. Entries are written on the day they describe.

## Day 1 — 2026-12-15
**Hours worked:** 0.5
**Shipped today:** Nothing built. I read the assignment brief once, carefully.
**Learned:** This is a product assignment more than a coding test. A quarter of the score is go-to-market, unit economics and real customer conversations, and the first review is automated, so exact file names and the git history matter as much as the code.
**Stuck on:** Nothing yet, since I hadn't started building.
**Tomorrow:** Break the brief into a requirement checklist, pick a name and a stack, and set up the repo.

## Day 2 — 2026-12-16
**Hours worked:** 4
**Shipped today:** Turned the brief into a requirement checklist, named the product TokenTrim and chose the stack (React + Vite + TypeScript + Tailwind, FastAPI, Postgres on Neon, Groq, Vercel). Created the GitHub repo and set up the monorepo with linting, strict type checks, tests and a GitHub Actions workflow, then deployed it to Vercel as a single project with a health endpoint. Read the official pricing pages of all six providers and built a pricing catalogue of 36 models, with quality tiers per task type backed by the Artificial Analysis and Arena leaderboards. Wrote the deterministic cost engine (model switch or routing, then caching, then batch, then the 20% Meterline discount) behind `/api/estimate`, including a randomised test that the levers never double-count. Built the landing page, the multi-line workload form that survives reloads, and the results page with a lever chart and the top three alternatives per workload. Ended the day with an audit of everything against the brief to see what is still missing, and sent my first customer-interview requests.
**Learned:** Pricing pages are full of traps. Groq lists its Llama models as "Contact Sales" with no public price, so I used the gpt-oss models it does price. Gemini 3.8 Flash doubles in price on 1 January. DeepSeek has no batch API but halves its prices off-peak. Mistral's FAQ and its docs disagree on one price. OpenAI hides its long-context prices behind a toggle, which I only found when I re-checked the pages myself. Caching can cost more than it saves at low traffic because of cache-write fees, so the engine estimates the hit rate from request volume. A single-page app can't give each shared report its own link preview, because link crawlers don't run JavaScript, so share pages will need to be rendered on the server.
**Stuck on:** Vercel detected the repo as several separate apps; choosing the "Other" preset let my own config deploy it as one. `uv` failed with a certificate error on my machine until I set `UV_SYSTEM_CERTS=1`. Placing cheap models in quality tiers honestly was hard: some have no benchmark score, so they can be entered but are never recommended. I also pasted my Groq key into `.env.example` by mistake; I caught it before committing and moved it to the git-ignored `.env`. The audit showed the engine overstates some savings (automatic caching, DeepSeek peak pricing), which I'll fix next.
**Tomorrow:** The plain-English intake through Groq: schema-checked JSON, a review step before any cost is calculated, and a fallback to the manual form. Add rate limits and a daily spend cap, fix the engine issues from the audit, and write PROMPTS.md.
