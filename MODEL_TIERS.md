# Model tiers

TokenTrim recommends a cheaper model only if it meets the user's quality requirement for that task type. This file explains which models qualify, and why. The machine-readable version the engine uses is [`backend/app/data/tiers.json`](backend/app/data/tiers.json).

| Tier | Meaning | Satisfies |
|---|---|---|
| **1** | Frontier | "must stay frontier", and everything below |
| **2** | Strong, a step below frontier | "good enough is fine", "cheapest that works" |
| **3** | Efficient | "cheapest that works" only |
| — | Not placed | Never recommended for that task |

## Evidence sources (all read 2026-12-16)

| Key | Source | What it measures |
|---|---|---|
| AA | [Artificial Analysis Intelligence Index v5.0.2](https://artificialanalysis.ai/leaderboards/models) | Composite score across reasoning, knowledge, coding and agentic evals |
| Arena Text | [Arena Text leaderboard](https://arena.ai/leaderboard/text) (dated 15 Dec 2026, 430 models) | Human preference in blind chat comparisons |
| Arena WebDev | [Arena WebDev leaderboard](https://arena.ai/leaderboard/webdev) (dated 15 Dec 2026, 173 models) | Human preference on building web apps (our code-generation signal) |
| Google docs | [Gemini 3.5 Flash-Lite model page](https://aistudio.google.com/docs/models/gemini-3.5-flash-lite) | Provider's stated intended use |

The variant behind each score is the one the leaderboard lists, for example "GPT-6.3 Astra (Max)". Scores at high reasoning effort can overstate what the same model does at default settings. See [Where we used judgment](#where-we-used-judgment).

## Placement rules

The rules are written down before looking at prices, so cost can't sway a placement.

| Task type | Tier 1 | Tier 2 | Tier 3 |
|---|---|---|---|
| Chat, RAG/Q&A, summarisation, classification/extraction | AA ≥ 59 | AA 45–58 | AA 20–44 |
| Code generation | Arena WebDev ≥ 1,750 (or AA ≥ 59 if not on WebDev) | WebDev 1,700–1,749 (or AA 45–58) | AA 20–44 |
| Agentic / multi-step | AA ≥ 59 | AA 45–58 | AA 30–44 (stricter floor) |

Exception: a model below AA 20 can be tier 3 for classification/extraction only if its provider's documentation explicitly positions it for that work.

## Placements

| Model | AA | Arena Text | Arena WebDev | Chat | Classif. | Summ. | Code | RAG | Agentic |
|---|---|---|---|---|---|---|---|---|---|
| GPT-6.3 Astra | 64 | 1,549 (#1) | 1,949 (#1) | 1 | 1 | 1 | 1 | 1 | 1 |
| GPT-6.2 Sol | 57 | — | 1,755 (#9) | 2 | 2 | 2 | **1** | 2 | 2 |
| GPT-6.1 Terra | 51 | — | — | 2 | 2 | 2 | 2 | 2 | 2 |
| GPT-6 Luna | 28 | — | — | 3 | 3 | 3 | 3 | 3 | — |
| Claude Fable 5.2 | 65 | 1,507 (#6) | 1,817 (#3) | 1 | 1 | 1 | 1 | 1 | 1 |
| Claude Opus 5.5 | 59 | 1,504 (#7) | 1,818 (#2) | 1 | 1 | 1 | 1 | 1 | 1 |
| Claude Sonnet 5.5 | 55 | — | 1,771 (#5) | 2 | 2 | 2 | **1** | 2 | 2 |
| Claude Haiku 5.5 | 37 | — | — | 3 | 3 | 3 | 3 | 3 | 3 |
| Gemini 4 Carbon | 60 | 1,528 (#2) | 1,758 (#7) | 1 | 1 | 1 | 1 | 1 | 1 |
| Gemini 4 Neon | 62 | 1,511 (#5) | 1,758 (#8) | 1 | 1 | 1 | 1 | 1 | 1 |
| Gemini 4 Hydrogen | 54 | 1,495 (#15) | — | 2 | 2 | 2 | 2 | 2 | 2 |
| Gemini 3.5 Flash-Lite | 12 | — | — | — | 3 | — | — | — | — |
| Mistral Large 4 | 26 | — | — | 3 | 3 | 3 | 3 | 3 | — |
| DeepSeek V4 Pro | 23 | 1,458 | — | 3 | 3 | 3 | 3 | 3 | — |
| DeepSeek V4.1 Flash | 41 | — | 1,710 | 3 | 3 | 3 | **2** | 3 | 3 |

**Bold** marks a placement where the task-specific benchmark moved a model away from its general tier.

## Models we accept as input but never recommend

A user can pick any of these as their *current* model, so their spend is costed correctly. The engine never suggests switching *to* them:

- **Previous-generation models** (GPT-5.5, GPT-5.4 family, GPT-4.1, GPT-4o families, Claude Opus 5, Sonnet 5, Sonnet 4.6, Haiku 4.5, Gemini 3.8 and 3.6 Flash). The current generation is cheaper or better, and for most of them we didn't capture context windows. Gemini 3.8 and 3.6 Flash double in price on 1 Jan 2027, and Google labels them previous-generation.
- **No benchmark score on the sources we checked:** Ministral 3 (14B, 8B, 3B) and gpt-oss-20b on Groq. Without a score, any tier would be a guess.
- **Benchmark too weak to support a placement:**
  - Mistral Small 4 (reasoning) and gpt-oss-120b (high) both score 4 on AA v5.0.2, re-checked on each model's AA page on 17 Dec 2026. Their providers' docs don't position them for a specific easy task the way Google does for Flash-Lite.
  - So they get no tier, even though they're cheap. We'd rather miss a saving than recommend a model we can't defend.
- **Preview:** Qwen3.8 27B on Groq.

## Where we used judgment

1. **The tier cut-offs (59, 45, 20, 30)** are ours.
   - They follow natural gaps in the AA scores. For example, nothing scores between 59 and 57, or between 51 and 41.
   - They keep the group of models Arena ranks highest for text (#1–#7) together in tier 1.
   - A different reviewer could reasonably move a cut-off by a few points. Changing one row in `tiers.json` re-ranks every report.
2. **Code generation uses Arena WebDev** rather than AA, because it's the closest public signal to "write working code" that we found with scores for these models.
   - This promotes GPT-6.2 Sol and Claude Sonnet 5.5 to tier 1 for code, and DeepSeek V4.1 Flash to tier 2.
   - WebDev measures front-end app building, so it's an imperfect proxy for back-end or data code.
3. **The agentic floor is higher (AA ≥ 30 for tier 3)** because errors compound across steps: a model that's right 90% of the time on each of 10 steps completes all 10 only about 35% of the time.
   - This removes GPT-6 Luna, Mistral Large 4 and DeepSeek V4 Pro from agentic work.
4. **Classification is not made easier than other tasks**, except for Flash-Lite's documented use.
   - We considered moving every model up a tier for classification and summarisation, because those tasks are easier.
   - We rejected it: we found no public benchmark that measures easy-task quality separately.
5. **Reasoning-effort variants:** leaderboards score models at "Max" or "xHigh" effort, which costs more output tokens than default settings.
   - TokenTrim costs the output tokens the user enters, so a user running a model at low effort may see lower quality than its tier implies.
   - The results page will say so.
6. **The DeepSeek V4.1 Flash WebDev score** is for the dated variant "V4.1-Flash-20261214". DeepSeek's pricing page says the `deepseek-flash` endpoint is currently served by that version (V4.1-Flash-1214).
