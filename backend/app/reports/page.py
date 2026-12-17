"""Server-rendered head tags for /r/{id}, so link previews work without JavaScript.

Crawlers (X, LinkedIn, Slack, WhatsApp) don't run the single-page app, so /r/{id} is served by
the API: it takes the built index.html, swaps the title and description, and adds Open Graph and
X card tags. People get the same index.html, and the app then loads the report itself.

The index.html is fetched from the site's own static origin and cached per process. If that ever
fails, a minimal page with the same tags and a link to the report is returned instead.
"""

from __future__ import annotations

import html
import re
import time
from urllib.parse import urlsplit

import httpx
from fastapi import Request

from app.core.config import get_settings
from app.engine.types import WorkloadReport
from app.reports.og import HEIGHT, WIDTH, share_description, share_title

INDEX_TTL_SECONDS = 600
_index_cache: dict[str, tuple[float, str]] = {}


def public_origin(request: Request) -> str:
    """https://host of the site as the visitor sees it (behind Vercel's proxy)."""
    settings = get_settings()
    configured = settings.public_base_url.rstrip("/")
    if settings.is_production and configured.startswith("https://"):
        return configured
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip()
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host.split(',')[0].strip()}"


def _trusted_static_origin(origin: str) -> bool:
    """Only fetch index.html from our own deployments or a local dev server (no SSRF via Host)."""
    host = urlsplit(origin).hostname or ""
    configured = urlsplit(get_settings().public_base_url).hostname or ""
    return host in {configured, "localhost", "127.0.0.1"} or host.endswith(".vercel.app")


def load_index_html(origin: str) -> str | None:
    if not _trusted_static_origin(origin):
        return None
    cached = _index_cache.get(origin)
    if cached and time.monotonic() - cached[0] < INDEX_TTL_SECONDS:
        return cached[1]
    try:
        res = httpx.get(f"{origin}/index.html", timeout=4, follow_redirects=False)
    except httpx.HTTPError:
        return None
    if res.status_code != 200 or "<head" not in res.text:
        return None
    _index_cache[origin] = (time.monotonic(), res.text)
    return res.text


def head_tags(*, title: str, description: str, url: str, image: str | None, noindex: bool = False) -> str:
    def meta(attr: str, key: str, value: str) -> str:
        return f'<meta {attr}="{key}" content="{html.escape(value, quote=True)}" />'

    tags = [
        f"<title>{html.escape(title)}</title>",
        meta("name", "description", description),
        meta("property", "og:type", "website"),
        meta("property", "og:site_name", "TokenTrim"),
        meta("property", "og:title", title),
        meta("property", "og:description", description),
        meta("property", "og:url", url),
        meta("name", "twitter:card", "summary_large_image" if image else "summary"),
        meta("name", "twitter:title", title),
        meta("name", "twitter:description", description),
        f'<link rel="canonical" href="{html.escape(url, quote=True)}" />',
    ]
    if image:
        tags += [
            meta("property", "og:image", image),
            meta("property", "og:image:type", "image/png"),
            meta("property", "og:image:width", str(WIDTH)),
            meta("property", "og:image:height", str(HEIGHT)),
            meta("property", "og:image:alt", title),
            meta("name", "twitter:image", image),
        ]
    if noindex:
        tags.append(meta("name", "robots", "noindex"))
    return "\n    ".join(tags)


_TITLE_RE = re.compile(r"<title>.*?</title>", re.DOTALL | re.IGNORECASE)
_DESCRIPTION_RE = re.compile(r'<meta\s+name="description"[^>]*>', re.IGNORECASE)


def inject(index_html: str, tags: str) -> str:
    out = _DESCRIPTION_RE.sub("", _TITLE_RE.sub("", index_html, count=1), count=1)
    return out.replace("</head>", f"    {tags}\n  </head>", 1)


def fallback_page(tags: str, link: str) -> str:
    href = html.escape(link, quote=True)
    return (
        '<!doctype html>\n<html lang="en">\n  <head>\n    <meta charset="UTF-8" />\n'
        '    <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
        f"    {tags}\n  </head>\n  <body>\n"
        f'    <p><a href="{href}">Open this TokenTrim report</a></p>\n  </body>\n</html>\n'
    )


def report_page(request: Request, report_id: str, report: WorkloadReport | None) -> str:
    origin = public_origin(request)
    url = f"{origin}/r/{report_id}"
    if report is None:
        tags = head_tags(
            title="Report not found · TokenTrim",
            description="This report link doesn't exist. Run a free audit of your own LLM API spend.",
            url=url,
            image=None,
            noindex=True,
        )
    else:
        tags = head_tags(
            title=share_title(report),
            description=share_description(report),
            url=url,
            image=f"{origin}/og/{report_id}.png",
        )
    index = load_index_html(origin)
    return inject(index, tags) if index else fallback_page(tags, f"{origin}/")
