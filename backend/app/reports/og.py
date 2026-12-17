"""Share copy and the dynamic Open Graph image (1200x630 PNG) for a saved report.

Drawn with Pillow and its bundled FreeType font, so there is no font file or headless browser
to ship. X, LinkedIn, Slack and iMessage all accept PNG; none of them accept SVG previews.
"""

from __future__ import annotations

import io
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from app.engine.types import WorkloadReport

WIDTH, HEIGHT = 1200, 630
BG = (15, 23, 42)  # slate-900
BRAND = (16, 185, 129)  # emerald-500
BRAND_DARK = (4, 120, 87)  # emerald-700 (logo)
TEXT = (248, 250, 252)  # slate-50
MUTED = (148, 163, 184)  # slate-400 on slate-900: 7:1 contrast
PANEL = (30, 41, 59)  # slate-800


def usd(value: float) -> str:
    return f"${value:,.2f}" if abs(value) < 100 else f"${value:,.0f}"


def savings_share(report: WorkloadReport) -> float:
    current = report.totals.current_monthly
    return report.totals.monthly_savings / current if current > 0 else 0.0


def share_title(report: WorkloadReport) -> str:
    t = report.totals
    if report.verdict == "efficient":
        return "This LLM stack is already efficient · TokenTrim"
    return f"This team could save {usd(t.monthly_savings)}/month on LLM APIs · TokenTrim"


def share_description(report: WorkloadReport) -> str:
    t = report.totals
    models = ", ".join(_model_names(report))
    if report.verdict == "efficient":
        return (
            f"{usd(t.current_monthly)}/month on {models}, within $50 of the cheapest setup that meets "
            "its quality needs. Run a free audit of your own LLM spend."
        )
    return (
        f"From {usd(t.current_monthly)} to {usd(t.optimized_monthly)} a month on {models} "
        f"({savings_share(report):.0%} less, {usd(t.annual_savings)} a year). "
        "Run a free audit of your own LLM spend."
    )


def _model_names(report: WorkloadReport, limit: int = 3) -> list[str]:
    names: list[str] = []
    for line in report.lines:
        if line.model_name not in names:
            names.append(line.model_name)
    more = len(names) - limit
    return [*names[:limit], f"{more} more"] if more > 0 else names


@lru_cache(maxsize=16)
def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    return ImageFont.load_default(size=size)


def _fit(draw: ImageDraw.ImageDraw, text: str, max_width: int, size: int, min_size: int = 24) -> int:
    """Largest font size <= size at which the (bold) text fits in max_width."""
    while size > min_size:
        if draw.textlength(text, font=_font(size)) + size // 12 <= max_width:
            return size
        size -= 4
    return min_size


def _text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    size: int,
    fill: tuple[int, int, int],
    bold: bool = False,
) -> None:
    # The bundled font has no bold face; a thin stroke in the same colour reads as bold.
    stroke = max(1, size // 28) if bold else 0
    draw.text(xy, text, font=_font(size), fill=fill, stroke_width=stroke, stroke_fill=fill)


def render_og_image(report: WorkloadReport, host: str) -> bytes:
    image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(image)
    pad = 72

    # Brand row: the same mark as the site logo.
    draw.rounded_rectangle((pad, 56, pad + 56, 112), radius=12, fill=BRAND_DARK)
    draw.line((pad + 16, 74, pad + 40, 74), fill=TEXT, width=5)
    draw.line((pad + 28, 74, pad + 28, 98), fill=TEXT, width=5)
    draw.line((pad + 19, 89, pad + 28, 98, pad + 37, 89), fill=TEXT, width=5, joint="curve")
    _text(draw, (pad + 76, 62), "TokenTrim", 40, TEXT, bold=True)
    _text(draw, (pad + 300, 70), "LLM cost audit", 30, MUTED)

    t = report.totals
    if report.verdict == "efficient":
        kicker, headline = "Already efficient", "Nothing big to cut"
        sub = f"{usd(t.current_monthly)}/month, less than $50 a month left to save"
    else:
        kicker = "This team could save"
        headline = f"{usd(t.monthly_savings)}/month"
        sub = (
            f"{usd(t.annual_savings)} a year · {savings_share(report):.0%} off {usd(t.current_monthly)}/month"
        )

    _text(draw, (pad, 170), kicker, 44, MUTED)
    size = _fit(draw, headline, WIDTH - 2 * pad, 150)
    _text(draw, (pad, 228), headline, size, BRAND, bold=True)
    sub_size = _fit(draw, sub, WIDTH - 2 * pad, 42)
    _text(draw, (pad, 408), sub, sub_size, TEXT)

    # Footer panel: models audited and the call to action.
    draw.rectangle((0, HEIGHT - 110, WIDTH, HEIGHT), fill=PANEL)
    models = "Models: " + ", ".join(_model_names(report))
    _text(draw, (pad, HEIGHT - 76), models, _fit(draw, models, 640, 30, 20), MUTED)
    cta = f"Audit yours free at {host}"
    cta_size = _fit(draw, cta, 420, 30, 20)
    _text(
        draw,
        (WIDTH - pad - int(draw.textlength(cta, font=_font(cta_size))), HEIGHT - 76),
        cta,
        cta_size,
        TEXT,
    )

    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
