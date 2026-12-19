import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

LINE = {
    "model_id": "gpt-6.3-astra",
    "requests_per_month": 40_000,
    "avg_input_tokens": 3_000,
    "avg_output_tokens": 300,
    "task_type": "chat",
    "quality": "good_enough",
    "cached_prefix_share": 0.7,
    "batchable_share": 0.0,
}


def test_models_endpoint_lists_catalogue() -> None:
    body = client.get("/api/models").json()
    assert body["pricing_version"] == "2026-12-17"
    ids = {m["id"] for m in body["models"]}
    assert {"gpt-6.3-astra", "claude-haiku-5-5", "deepseek-flash", "gpt-oss-120b"} <= ids


def test_estimate_endpoint_returns_report() -> None:
    res = client.post("/api/estimate", json={"lines": [LINE]})
    assert res.status_code == 200
    body = res.json()
    assert body["totals"]["current_monthly"] > body["totals"]["optimized_monthly"]
    assert body["lines"][0]["options"]


def test_estimate_rejects_unknown_model_and_bad_shares() -> None:
    assert client.post("/api/estimate", json={"lines": [{**LINE, "model_id": "nope"}]}).status_code == 422
    bad = {**LINE, "cached_prefix_share": 2}
    assert client.post("/api/estimate", json={"lines": [bad]}).status_code == 422


def test_landing_page_example_matches_the_engine() -> None:
    path = Path(__file__).parents[2] / "frontend" / "src" / "data" / "example.json"
    example = json.loads(path.read_text(encoding="utf-8"))
    totals = client.post("/api/estimate", json={"lines": example["lines"]}).json()["totals"]
    assert round(totals["current_monthly"]) == example["current_monthly"]
    assert round(totals["optimized_monthly"]) == example["optimized_monthly"]


def test_every_app_route_is_served_by_vercel_and_unknown_urls_are_not() -> None:
    """Unknown URLs must fall through to 404.html, so there is no catch-all rewrite."""
    root = Path(__file__).parents[2]
    app_tsx = (root / "frontend" / "src" / "App.tsx").read_text(encoding="utf-8")
    rewrites = json.loads((root / "vercel.json").read_text(encoding="utf-8"))["rewrites"]
    patterns = [re.compile(r["source"]) for r in rewrites]
    routes = [r for r in re.findall(r'<Route path="([^"]+)"', app_tsx) if r not in {"/", "*"}]
    assert routes
    for route in routes:
        assert any(p.fullmatch(route) for p in patterns), route
    assert not any(p.fullmatch("/no-such-page") for p in patterns)
