# Pricing sources

Every price the TokenTrim cost engine uses, with the official page it came from and the date it was checked.
This file is generated from [`backend/app/data/pricing.json`](backend/app/data/pricing.json) by
`uv run python scripts/gen_pricing_sources.py`; a test fails if the two disagree.

All prices are USD per 1M tokens, standard (synchronous) tier, list price.

## How the numbers were collected

- Each provider's official pricing page was read on 2026-12-16; model ids, context windows and caching rules
  come from the same provider's model and caching documentation (URLs per provider below).
- **Announced price changes within 31 days are applied**, because reports project spend forward:
  Gemini 3.8/3.6 Flash double on 2027-01-01, and Gemini 4 cache writes cost 1.25x input from 2027-01-12.
- **DeepSeek** lists peak and off-peak rates. TokenTrim uses the peak rate as list price and treats
  off-peak (half price) as the "can wait" lever, because DeepSeek documents no Batch API.
- **Groq**: the Llama 3.1 8B and Llama 3.3 70B rows on Groq's model page say "Contact Sales" (Enterprise),
  so no public Llama price exists to cite. The open-weight models priced publicly on Groq are
  OpenAI's gpt-oss-120b and gpt-oss-20b, which are used instead. groq.com/pricing itself listed no prices.
- **Mistral**: the docs pricing table ($0.70/$2.10 for Mistral Large 4) disagrees with the mistral.ai/pricing
  FAQ ($0.50/$1.50 for "Mistral Large"). The table is used, including its Batch tab for batch prices.
- **Spot-check:** after collecting the figures, the headline rows for Anthropic, OpenAI (Short and Long
  context, Standard and Batch), Mistral (Standard and Batch), DeepSeek, Gemini and Groq were re-read
  directly from the live pages on 2026-12-16.
- Where a field is not documented on the pages read, the engine makes the conservative choice and the
  model's note says so. Nothing was filled in from memory.


## OpenAI

Pricing: <https://developers.openai.com/api/docs/pricing> · Caching: <https://developers.openai.com/api/docs/guides/prompt-caching> · Batch: <https://developers.openai.com/api/docs/pricing>  
Deferred-traffic lever: Batch API. Caching is automatic.

- GPT-6.3 Astra (`gpt-6.3-astra`) (prompts ≤ 272,000 tokens): input $8.00 / output $40.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $10.00 / read $0.40 per 1M tokens (min 1,024 tokens, 30-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $4.00 / output $20.00; cached read $0.20 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
- GPT-6.3 Astra (`gpt-6.3-astra`) (prompts > 272,000 tokens): input $16.00 / output $60.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $20.00 / read $0.80 per 1M tokens (min 1,024 tokens, 30-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $8.00 / output $30.00; cached read $0.40 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: 1,050,000 tokens
  - Note: For GPT-6.3 Astra, Long rates apply to the entire request once input exceeds 272K tokens.
- GPT-6.2 Sol (`gpt-6.2-sol`) (prompts ≤ 272,000 tokens): input $2.00 / output $10.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $2.50 / read $0.10 per 1M tokens (min 1,024 tokens, 30-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $1.00 / output $5.00; cached read $0.05 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
- GPT-6.2 Sol (`gpt-6.2-sol`) (prompts > 272,000 tokens): input $4.00 / output $15.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $5.00 / read $0.20 per 1M tokens (min 1,024 tokens, 30-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $2.00 / output $7.50; cached read $0.10 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: 1,050,000 tokens
- GPT-6.1 Terra (`gpt-6.1-terra`) (prompts ≤ 272,000 tokens): input $1.00 / output $5.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $1.25 / read $0.05 per 1M tokens (min 1,024 tokens, 30-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.50 / output $2.50; cached read $0.025 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
- GPT-6.1 Terra (`gpt-6.1-terra`) (prompts > 272,000 tokens): input $2.00 / output $7.50 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $2.50 / read $0.10 per 1M tokens (min 1,024 tokens, 30-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $1.00 / output $3.75; cached read $0.05 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: 1,050,000 tokens
- GPT-6 Luna (`gpt-6-luna`) (prompts ≤ 272,000 tokens): input $0.10 / output $0.50 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $0.125 / read $0.01 per 1M tokens (min 1,024 tokens, 30-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.05 / output $0.25; cached read $0.005 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
- GPT-6 Luna (`gpt-6-luna`) (prompts > 272,000 tokens): input $0.20 / output $0.75 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $0.25 / read $0.02 per 1M tokens (min 1,024 tokens, 30-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.10 / output $0.375; cached read $0.01 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: 1,050,000 tokens
- GPT-5.5 (`gpt-5.5`) [legacy] (prompts ≤ 272,000 tokens): input $5.00 / output $30.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $5.00 / read $0.50 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $2.50 / output $15.00; cached read $0.25 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
- GPT-5.5 (`gpt-5.5`) [legacy] (prompts > 272,000 tokens): input $10.00 / output $45.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $10.00 / read $1.00 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: not modelled (not offered, or rate not captured; see note) — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: not captured tokens
  - Note: Previous generation. Context window not captured from the models page.
- GPT-5.4 (`gpt-5.4`) [legacy] (prompts ≤ 272,000 tokens): input $2.50 / output $15.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $2.50 / read $0.25 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $1.25 / output $7.50; cached read $0.13 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
- GPT-5.4 (`gpt-5.4`) [legacy] (prompts > 272,000 tokens): input $5.00 / output $22.50 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $5.00 / read $0.50 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: not modelled (not offered, or rate not captured; see note) — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: not captured tokens
  - Note: Previous generation.
- GPT-5.4 mini (`gpt-5.4-mini`) [legacy]: input $0.75 / output $4.50 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $0.75 / read $0.075 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.375 / output $2.25; cached read $0.0375 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: not captured tokens
  - Note: Previous generation.
- GPT-5.4 nano (`gpt-5.4-nano`) [legacy]: input $0.20 / output $1.25 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $0.20 / read $0.02 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.10 / output $0.625; cached read $0.01 — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: not captured tokens
  - Note: Previous generation.
- GPT-4.1 (`gpt-4.1`) [legacy]: input $2.00 / output $8.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $2.00 / read $0.50 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $1.00 / output $4.00 (does not stack with caching) — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: not captured tokens
  - Note: Older generation.
- GPT-4.1 mini (`gpt-4.1-mini`) [legacy]: input $0.40 / output $1.60 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $0.40 / read $0.10 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.20 / output $0.80 (does not stack with caching) — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: not captured tokens
  - Note: Older generation.
- GPT-4o (`gpt-4o`) [legacy]: input $2.50 / output $10.00 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $2.50 / read $1.25 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $1.25 / output $5.00 (does not stack with caching) — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: not captured tokens
  - Note: Older generation.
- GPT-4o mini (`gpt-4o-mini`) [legacy]: input $0.15 / output $0.60 per 1M tokens — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Prompt caching: write $0.15 / read $0.075 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://developers.openai.com/api/docs/guides/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.075 / output $0.30 (does not stack with caching) — https://developers.openai.com/api/docs/pricing — checked 2026-12-16
  - Context window: not captured tokens
  - Note: Older generation.

## Anthropic

Pricing: <https://platform.claude.com/docs/en/about-claude/pricing> · Caching: <https://platform.claude.com/docs/en/build-with-claude/prompt-caching> · Batch: <https://platform.claude.com/docs/en/about-claude/pricing>  
Deferred-traffic lever: Message Batches API. Caching is opt-in.

- Claude Fable 5.2 (`claude-fable-5-2`): input $8.00 / output $40.00 per 1M tokens — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Prompt caching: write $10.00 / read $0.20 per 1M tokens (min 512 tokens, 5-min lifetime assumed) — https://platform.claude.com/docs/en/build-with-claude/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $4.00 / output $20.00; cached read $0.10 — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Batch cache prices derived from Anthropic's statement that caching multipliers stack with the 50% Batch API discount.
- Claude Opus 5.5 (`claude-opus-5-5`): input $4.00 / output $20.00 per 1M tokens — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Prompt caching: write $5.00 / read $0.20 per 1M tokens (min 512 tokens, 5-min lifetime assumed) — https://platform.claude.com/docs/en/build-with-claude/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $2.00 / output $10.00; cached read $0.10 — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Batch cache prices derived from Anthropic's stacking statement.
- Claude Sonnet 5.5 (`claude-sonnet-5-5`): input $2.00 / output $10.00 per 1M tokens — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Prompt caching: write $2.50 / read $0.10 per 1M tokens (min 512 tokens, 5-min lifetime assumed) — https://platform.claude.com/docs/en/build-with-claude/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $1.00 / output $5.00; cached read $0.05 — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Batch cache prices derived from Anthropic's stacking statement.
- Claude Haiku 5.5 (`claude-haiku-5-5`) (prompts ≤ 100,000 tokens): input $0.10 / output $0.50 per 1M tokens — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Prompt caching: write $0.125 / read $0.01 per 1M tokens (min 512 tokens, 5-min lifetime assumed) — https://platform.claude.com/docs/en/build-with-claude/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.05 / output $0.25; cached read $0.005 — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
- Claude Haiku 5.5 (`claude-haiku-5-5`) (prompts > 100,000 tokens): input $0.50 / output $2.50 per 1M tokens — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Prompt caching: write $0.625 / read $0.05 per 1M tokens (min 512 tokens, 5-min lifetime assumed) — https://platform.claude.com/docs/en/build-with-claude/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.25 / output $1.25; cached read $0.025 — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Prompts over 100,000 tokens are billed at the higher band. Batch cache prices derived from Anthropic's stacking statement.
- Claude Opus 5 (`claude-opus-5`) [legacy]: input $5.00 / output $25.00 per 1M tokens — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Prompt caching: write $6.25 / read $0.50 per 1M tokens (min 512 tokens, 5-min lifetime assumed) — https://platform.claude.com/docs/en/build-with-claude/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $2.50 / output $12.50; cached read $0.25 — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Previous generation.
- Claude Sonnet 5 (`claude-sonnet-5`) [legacy]: input $2.00 / output $10.00 per 1M tokens — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Prompt caching: write $2.50 / read $0.20 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://platform.claude.com/docs/en/build-with-claude/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $1.00 / output $5.00; cached read $0.10 — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Previous generation.
- Claude Sonnet 4.6 (`claude-sonnet-4-6`) [legacy]: input $3.00 / output $15.00 per 1M tokens — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Prompt caching: write $3.75 / read $0.30 per 1M tokens (min 1,024 tokens, 5-min lifetime assumed) — https://platform.claude.com/docs/en/build-with-claude/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $1.50 / output $7.50; cached read $0.15 — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Older generation.
- Claude Haiku 4.5 (`claude-haiku-4-5-20251001`) [legacy]: input $1.00 / output $5.00 per 1M tokens — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Prompt caching: write $1.25 / read $0.10 per 1M tokens (min 4,096 tokens, 5-min lifetime assumed) — https://platform.claude.com/docs/en/build-with-claude/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.50 / output $2.50; cached read $0.05 — https://platform.claude.com/docs/en/about-claude/pricing — checked 2026-12-16
  - Context window: 200,000 tokens
  - Note: Older generation.

## Google Gemini

Pricing: <https://aistudio.google.com/docs/pricing> · Caching: <https://aistudio.google.com/docs/caching> · Batch: <https://aistudio.google.com/docs/batch-api>  
Deferred-traffic lever: Batch API. Caching is automatic.

- Gemini 4 Carbon (`gemini-4-carbon`): input $4.00 / output $20.00 per 1M tokens — https://aistudio.google.com/docs/pricing — checked 2026-12-16
  - Prompt caching: write $5.00 / read $0.20 per 1M tokens (min 4,096 tokens, 5-min lifetime assumed) — https://aistudio.google.com/docs/caching — checked 2026-12-16
  - Batch / deferred: input $2.00 / output $10.00; cached read $0.10 — https://aistudio.google.com/docs/batch-api — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Cache writes cost 1.25x input from 2027-01-12 (announced on the pricing page); batch jobs keep free implicit caching with no write charge.
- Gemini 4 Neon (`gemini-4-neon`): input $3.00 / output $15.00 per 1M tokens — https://aistudio.google.com/docs/pricing — checked 2026-12-16
  - Prompt caching: write $3.75 / read $0.15 per 1M tokens (min 4,096 tokens, 5-min lifetime assumed) — https://aistudio.google.com/docs/caching — checked 2026-12-16
  - Batch / deferred: input $1.50 / output $7.50; cached read $0.075 — https://aistudio.google.com/docs/batch-api — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Cache writes cost 1.25x input from 2027-01-12 (announced).
- Gemini 4 Hydrogen (`gemini-4-hydrogen`): input $1.50 / output $7.50 per 1M tokens — https://aistudio.google.com/docs/pricing — checked 2026-12-16
  - Prompt caching: write $1.875 / read $0.075 per 1M tokens (min 4,096 tokens, 5-min lifetime assumed) — https://aistudio.google.com/docs/caching — checked 2026-12-16
  - Batch / deferred: input $0.75 / output $3.75; cached read $0.0375 — https://aistudio.google.com/docs/batch-api — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Cache writes cost 1.25x input from 2027-01-12 (announced).
- Gemini 3.8 Flash (`gemini-3.8-flash`) [legacy]: input $1.50 / output $7.50 per 1M tokens — https://aistudio.google.com/docs/pricing — checked 2026-12-16
  - Prompt caching: write $1.50 / read $0.15 per 1M tokens (min 4,096 tokens, 5-min lifetime assumed) — https://aistudio.google.com/docs/caching — checked 2026-12-16
  - Batch / deferred: input $0.75 / output $3.75; cached read $0.075 — https://aistudio.google.com/docs/batch-api — checked 2026-12-16
  - Context window: 1,048,576 tokens
  - Note: Uses the price effective 2027-01-01 ($1.50/$7.50); through 2026-12-31 it is $0.75/$3.75. Google lists it as previous-generation.
- Gemini 3.6 Flash (`gemini-3.6-flash`) [legacy]: input $1.50 / output $7.50 per 1M tokens — https://aistudio.google.com/docs/pricing — checked 2026-12-16
  - Prompt caching: write $1.50 / read $0.15 per 1M tokens (min 4,096 tokens, 5-min lifetime assumed) — https://aistudio.google.com/docs/caching — checked 2026-12-16
  - Batch / deferred: input $0.75 / output $3.75; cached read $0.075 — https://aistudio.google.com/docs/batch-api — checked 2026-12-16
  - Context window: not captured tokens
  - Note: Uses the price effective 2027-01-01 ($1.50/$7.50); through 2026-12-31 it is $0.75/$3.75. Previous generation.
- Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`): input $0.30 / output $2.50 per 1M tokens — https://aistudio.google.com/docs/pricing — checked 2026-12-16
  - Prompt caching: write $0.30 / read $0.03 per 1M tokens (min 4,096 tokens, 5-min lifetime assumed) — https://aistudio.google.com/docs/caching — checked 2026-12-16
  - Batch / deferred: input $0.15 / output $1.25; cached read $0.015 — https://aistudio.google.com/docs/batch-api — checked 2026-12-16
  - Context window: 1,048,576 tokens

## Mistral AI

Pricing: <https://docs.mistral.ai/inference/pricing> · Caching: <https://docs.mistral.ai/inference/pricing> · Batch: <https://docs.mistral.ai/capabilities/batch/>  
Deferred-traffic lever: Batch API. Caching is opt-in.

- Mistral Large 4 (`mistral-large-4-0`): input $0.70 / output $2.10 per 1M tokens — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Prompt caching: write $0.70 / read $0.07 per 1M tokens (min 0 tokens, 5-min lifetime assumed) — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Batch / deferred: input $0.35 / output $1.05; cached read $0.035 — https://docs.mistral.ai/capabilities/batch/ — checked 2026-12-16
  - Context window: 1,000,000 tokens
  - Note: Docs pricing table ($0.70/$2.10) used; the mistral.ai/pricing FAQ quotes $0.50/$1.50 for 'Mistral Large'. Batch prices, including $0.035 cached batch input, are from the table's Batch tab. Cache lifetime and minimum length are not documented on the pages read (5 min / 0 assumed).
- Mistral Small 4 (`mistral-small-2603`): input $0.15 / output $0.60 per 1M tokens — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Prompt caching: not modelled (no cached price listed, or write rate not captured) — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Batch / deferred: input $0.075 / output $0.30 (does not stack with caching) — https://docs.mistral.ai/capabilities/batch/ — checked 2026-12-16
  - Context window: 256,000 tokens
  - Note: No cached-input price listed. Batch prices from the docs table's Batch tab.
- Ministral 3 14B (`ministral-14b-2512`): input $0.20 / output $0.20 per 1M tokens — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Prompt caching: not modelled (no cached price listed, or write rate not captured) — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Batch / deferred: input $0.10 / output $0.10 (does not stack with caching) — https://docs.mistral.ai/capabilities/batch/ — checked 2026-12-16
  - Context window: 256,000 tokens
  - Note: Batch prices from the docs table's Batch tab.
- Ministral 3 8B (`ministral-8b-2512`): input $0.15 / output $0.15 per 1M tokens — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Prompt caching: not modelled (no cached price listed, or write rate not captured) — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Batch / deferred: input $0.075 / output $0.075 (does not stack with caching) — https://docs.mistral.ai/capabilities/batch/ — checked 2026-12-16
  - Context window: 256,000 tokens
  - Note: Batch prices from the docs table's Batch tab.
- Ministral 3 3B (`ministral-3b-2512`): input $0.10 / output $0.10 per 1M tokens — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Prompt caching: not modelled (no cached price listed, or write rate not captured) — https://docs.mistral.ai/inference/pricing — checked 2026-12-16
  - Batch / deferred: input $0.05 / output $0.05 (does not stack with caching) — https://docs.mistral.ai/capabilities/batch/ — checked 2026-12-16
  - Context window: 256,000 tokens
  - Note: Batch prices from the docs table's Batch tab.

## DeepSeek

Pricing: <https://api-docs.deepseek.com/quick_start/pricing> · Caching: <https://api-docs.deepseek.com/guides/kv_cache> · Batch: <https://api-docs.deepseek.com/quick_start/pricing>  
Deferred-traffic lever: off-peak hours (DeepSeek has no documented Batch API; off-peak rates are half of peak). Caching is automatic.

- DeepSeek V4 Pro (`deepseek-v4-pro`): input $1.32 / output $3.96 per 1M tokens — https://api-docs.deepseek.com/quick_start/pricing — checked 2026-12-17
  - Prompt caching: write $1.32 / read $0.044 per 1M tokens (min 0 tokens, 60-min lifetime assumed) — https://api-docs.deepseek.com/guides/kv_cache — checked 2026-12-17
  - Batch / deferred: input $0.66 / output $1.98; cached read $0.022 — https://api-docs.deepseek.com/quick_start/pricing — checked 2026-12-17
  - Context window: 1,000,000 tokens
  - Note: List price = peak rate; the 'batch' columns are DeepSeek's off-peak rates (half of peak). Peak hours are 01:00-04:00 and 06:00-10:00 UTC on weekdays (35 of 168 hours a week), so evenly spread traffic already pays off-peak rates about 79% of the time; only moving deferrable traffic fully off-peak counts as the batch lever. Cache eviction is 'a few hours to a few days'; 60 minutes assumed.
- DeepSeek V4.1 Flash (`deepseek-flash`): input $0.30 / output $1.20 per 1M tokens — https://api-docs.deepseek.com/quick_start/pricing — checked 2026-12-17
  - Prompt caching: write $0.30 / read $0.006 per 1M tokens (min 0 tokens, 60-min lifetime assumed) — https://api-docs.deepseek.com/guides/kv_cache — checked 2026-12-17
  - Batch / deferred: input $0.15 / output $0.60; cached read $0.003 — https://api-docs.deepseek.com/quick_start/pricing — checked 2026-12-17
  - Context window: 1,000,000 tokens
  - Note: Served by DeepSeek-V4.1-Flash-1214. List price = peak rate; 'batch' columns are off-peak rates (peak is 35 of 168 hours a week). DeepSeek publishes only two chat models, so it has no separate mid tier.

## Groq (open-weight models)

Pricing: <https://console.groq.com/docs/models> · Caching: <https://console.groq.com/docs/prompt-caching> · Batch: <https://console.groq.com/docs/batch>  
Deferred-traffic lever: Batch API. Caching is automatic.

- gpt-oss-120b (Groq) (`openai/gpt-oss-120b`): input $0.33 / output $0.71 per 1M tokens — https://console.groq.com/docs/models — checked 2026-12-16
  - Prompt caching: write $0.33 / read $0.165 per 1M tokens (min 1,024 tokens, 120-min lifetime assumed) — https://console.groq.com/docs/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.165 / output $0.355 (does not stack with caching) — https://console.groq.com/docs/batch — checked 2026-12-16
  - Context window: 131,072 tokens
  - Note: Cached input = documented 50% discount; batch = documented 50% discount, which does not stack with caching. Minimum cacheable length not captured verbatim (1024 assumed). Groq's Llama models are Enterprise 'Contact Sales' with no public price, so they are not in the catalogue.
- Qwen3.8 27B (Groq, preview) (`qwen/qwen3.8-27b`) [preview]: input $0.80 / output $4.00 per 1M tokens — https://console.groq.com/docs/models — checked 2026-12-16
  - Prompt caching: not modelled (no cached price listed, or write rate not captured) — https://console.groq.com/docs/prompt-caching — checked 2026-12-16
  - Batch / deferred: not modelled (not offered, or rate not captured; see note) — https://console.groq.com/docs/batch — checked 2026-12-16
  - Context window: 131,072 tokens
  - Note: Preview model; not listed as batch- or cache-eligible. Never recommended.
- gpt-oss-20b (Groq) (`openai/gpt-oss-20b`): input $0.17 / output $0.36 per 1M tokens — https://console.groq.com/docs/models — checked 2026-12-16
  - Prompt caching: write $0.17 / read $0.085 per 1M tokens (min 1,024 tokens, 120-min lifetime assumed) — https://console.groq.com/docs/prompt-caching — checked 2026-12-16
  - Batch / deferred: input $0.085 / output $0.18 (does not stack with caching) — https://console.groq.com/docs/batch — checked 2026-12-16
  - Context window: 131,072 tokens
  - Note: Cached input = documented 50% discount; batch = documented 50% discount, not stacked with caching.
