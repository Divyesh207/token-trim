"""Regenerate the repo-root PRICING_SOURCES.md from backend/app/data/pricing.json.

Usage (from backend/): uv run python scripts/gen_pricing_sources.py
"""

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.engine.catalog import load_catalog  # noqa: E402
from app.engine.pricing_doc import render_pricing_sources  # noqa: E402

TARGET = BACKEND.parent / "PRICING_SOURCES.md"

if __name__ == "__main__":
    TARGET.write_text(render_pricing_sources(load_catalog()), encoding="utf-8", newline="\n")
    print(f"wrote {TARGET}")
