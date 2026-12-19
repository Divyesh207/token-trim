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

## Day 3 — 2026-12-17
**Hours worked:** 4
**Shipped today:** Fixed the engine problems I found in yesterday's audit. Current spend now includes the caching that OpenAI, Gemini, DeepSeek and Groq apply automatically, so it isn't sold back as a saving. DeepSeek's off-peak half price is counted for evenly spread traffic. Gemini 3.8/3.6 Flash lines warn that they're priced at January's doubled rate. Routing is still shown when a model switch wins. The Meterline offer now triggers on self-serve savings only. The landing example went from $860 → $109 to $756 → $109 a month as a result. Built the plain-English intake: Groq's gpt-oss-120b turns a description into form lines using a strict JSON schema, and every value is validated in code. Estimated fields are marked "AI guess" for the user to review, and any failure falls back to the manual form. Added abuse protection: 15–2,000 characters, 5 requests a minute and 30 a day per hashed IP, and a daily spend cap kept in a Postgres ledger that reserves each call's worst-case cost before calling the model. Wrote PROMPTS.md and 31 new backend tests and 7 frontend tests. Connected Neon on Vercel and checked everything live: the 6th request in a minute is refused, and the ledger records the real cost of each call (about $0.001).
**Learned:** Groq's "strict" JSON schema is checked after generation, not during it. An enum on one field made the whole reply fail over a harmless mistake, so I loosened the schema and moved the check into code. The model also can't be trusted to say which values the user actually wrote: it marked "200k a night → 6M a month" as stated. So a number now only counts as stated if it appears in the user's text. A vague "ignore non-workloads" rule let a prompt injection through as a bogus line until I spelled out what isn't a workload. Groq's free tier allows about four intakes a minute across all users, which is fine at this scale but worth knowing.
**Stuck on:** Getting the live site to see its settings. Vercel only applies environment variables on a new deployment, Neon's integration had added a `TOKEN_TRIM_` prefix to the database variable, and `APP_ENV` had been saved with a different value. I added a `/api/health` check that shows which settings are present (true/false only) to find each problem, then made the code accept the prefixed name and corrected the value. On my machine, the antivirus's TLS inspection blocked calls to Groq until the backend used the Windows certificate store.
**Tomorrow:** Saved reports with a unique share link, Open Graph tags and a generated preview image; email capture stored in Neon with a confirmation email; the Meterline booking CTA and the "tell me when prices drop" signup.

## Day 4 — 2026-12-18
**Hours worked:** 5
**Shipped today:**
- **Saved reports and share links:** every Calculate now saves the report in Neon under a random 11-character id. Each report has a public page at `/r/{id}`. That page is rendered on the server with its own title, Open Graph and X card tags, plus a 1200×630 preview image showing the savings figure.
- **Contact details kept apart:** emails and companies live in a separate table from reports. The public page and API hide any company name or email address that appears in a workload label.
- **Lead forms:** built "Email me this report", the Meterline call request (shown above $1,000 a month of savings) and the "tell me when prices drop" signup (shown below $50). Sign-ups are stored; sending the actual price-drop alerts is a bonus feature and isn't built.
- **Lead form protection:** schema validation, a hidden honeypot field, per-IP rate limits, de-duplication, and two daily email caps, one per address and one for the whole site.
- **Email:** sending sits behind a small provider interface. It uses Gmail over SMTP with an app password, and Resend is kept as an option.
- **Docs:** wrote the scaling plan for 10,000 reports a day in ARCHITECTURE.md.
- **Tests and live checks:** 43 new backend tests and 9 new frontend tests. On the live site, I checked the share page, preview image, rate limit and redaction. I sent a real email through the site.

**Learned:**
- **Resend:** without a verified domain, it only delivers to the account owner's own inbox. A `.vercel.app` address can't be verified, and buying a domain wasn't worth it for this, so I switched to a free Gmail account over SMTP.
- **Gmail app passwords:** they only appear after 2-Step Verification is turned on.
- **Link previews:** crawlers need the tags in the first HTML response. The share route fetches the site's own `index.html` and adds the tags on the server, so link previews show the real report.
- **Vite's proxy shorthand:** it rewrites the Host header, so share links in local dev pointed at the backend port until I turned that off.
- **Pillow's built-in font:** it has no "→" glyph, so the preview image uses plain words instead.

**Stuck on:**
- **Email wasn't arriving at first:** the site said the email was sent, but it didn't show up right away. The live site also needed another redeploy before it picked up the SMTP settings.
- **Resend needs a domain:** I had to rework the email part once it was clear Resend wouldn't work without one.
- **No PageSpeed score for the share page yet:** the run stalled, so I still need one.

**Tomorrow:**
- **Lighthouse mobile:** run it on the audit, results and share pages, and fix whatever falls below the brief's limits.
- **Checks:** a mobile layout check and an accessibility pass. Return a real 404 for unknown pages.
- **Docs:** README screenshots, and first drafts of GTM, UNIT_ECONOMICS and METRICS.
