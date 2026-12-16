from pathlib import Path

from app.engine.catalog import load_catalog
from app.engine.pricing_doc import render_pricing_sources

DOC = Path(__file__).resolve().parents[3] / "PRICING_SOURCES.md"


def test_pricing_sources_doc_matches_the_catalogue() -> None:
    """PRICING_SOURCES.md must be regenerated whenever pricing.json changes."""
    expected = render_pricing_sources(load_catalog())
    assert DOC.read_text(encoding="utf-8") == expected, "run: uv run python scripts/gen_pricing_sources.py"
