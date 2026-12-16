"""Renders PRICING_SOURCES.md from the catalogue, so the doc and the engine can't disagree."""

from app.engine.catalog import Catalog, PriceBand

HEADER = """# Pricing sources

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
"""


def _money(value: float | None) -> str:
    """$2.50, $0.10, $0.0375: at least two decimals, more only when the price needs them."""
    if value is None:
        return "n/a"
    text = f"{value:,.4f}".rstrip("0")
    whole, _, cents = text.partition(".")
    return f"${whole}.{cents.ljust(2, '0')}"


def _band_label(band: PriceBand, previous: int | None) -> str:
    if band.max_prompt_tokens is not None:
        return f" (prompts ≤ {band.max_prompt_tokens:,} tokens)"
    if previous is not None:
        return f" (prompts > {previous:,} tokens)"
    return ""


def render_pricing_sources(catalog: Catalog) -> str:
    out = [HEADER]
    for provider in catalog.providers.values():
        out.append(f"\n## {provider.name}\n")
        out.append(
            f"Pricing: <{provider.pricing_url}> · Caching: <{provider.caching_url}> · "
            f"Batch: <{provider.batch_url}>  \n"
            f"Deferred-traffic lever: {provider.batch_label}. "
            f"Caching is {'automatic' if provider.automatic_caching else 'opt-in'}.\n"
        )
        for model in (m for m in catalog.models.values() if m.provider == provider.id):
            status = "" if model.status == "current" else f" [{model.status}]"
            previous: int | None = None
            for band in model.bands:
                label = _band_label(band, previous)
                out.append(
                    f"- {model.name} (`{model.api_id}`){status}{label}: input {_money(band.input)} / "
                    f"output {_money(band.output)} per 1M tokens — {provider.pricing_url} — "
                    f"checked {provider.checked}"
                )
                if band.cache_read is not None:
                    write = _money(band.cache_write if band.cache_write is not None else band.input)
                    lifetime = f"{model.cache_ttl_minutes:g}-min lifetime assumed"
                    caching = (
                        f"write {write} / read {_money(band.cache_read)} per 1M tokens "
                        f"(min {model.cache_min_tokens:,} tokens, {lifetime})"
                    )
                else:
                    caching = "not modelled (no cached price listed, or write rate not captured)"
                out.append(
                    f"  - Prompt caching: {caching} — {provider.caching_url} — checked {provider.checked}"
                )
                if band.has_batch:
                    stacking = (
                        f"; cached read {_money(band.batch_cache_read)}"
                        if band.batch_cache_read is not None
                        else " (does not stack with caching)"
                    )
                    batch = f"input {_money(band.batch_input)} / output {_money(band.batch_output)}{stacking}"
                else:
                    batch = "not modelled (not offered, or rate not captured; see note)"
                out.append(
                    f"  - Batch / deferred: {batch} — {provider.batch_url} — checked {provider.checked}"
                )
                previous = band.max_prompt_tokens
            context = f"{model.context_window:,}" if model.context_window else "not captured"
            out.append(f"  - Context window: {context} tokens")
            if model.price_note:
                out.append(f"  - Note: {model.price_note}")
    return "\n".join(out) + "\n"
