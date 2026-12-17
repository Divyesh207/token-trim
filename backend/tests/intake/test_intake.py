"""AI intake: LLM output validation, fallbacks, rate limits and the daily spend cap.

The LLM is replaced by a fake that returns canned replies, so these tests check our code's
handling of good, bad and hostile model output without calling Groq.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.routes.intake import get_llm_client
from app.core.store import MemoryStore, get_store, utc_day
from app.engine.catalog import load_catalog
from app.intake.llm import Completion, GroqClient, LLMError
from app.intake.prompt import SYSTEM_PROMPT_TEMPLATE
from app.intake.schema import EXTRACTION_JSON_SCHEMA, Extraction
from app.intake.service import InvalidOutputError, parse_extraction
from app.main import app

ROOT = Path(__file__).resolve().parents[3]
DESCRIPTION = "Support bot on GPT-4o, about 40k chats a month, plus a nightly job that tags tickets."


def llm_line(**overrides: Any) -> dict[str, Any]:
    line: dict[str, Any] = {
        "label": "Support bot",
        "model_mentioned": "GPT-4o",
        "model_id": "gpt-4o",
        "requests_per_month": 40_000,
        "avg_input_tokens": 3_000,
        "avg_output_tokens": 300,
        "task_type": "chat",
        "quality": "good_enough",
        "cached_prefix_share": 0.7,
        "batchable_share": 0.0,
        "stated": ["model_id", "requests_per_month"],
        "note": "Assumed a long system prompt.",
    }
    line.update(overrides)
    return line


class FakeLLM:
    def __init__(self, content: str | None = None, error: LLMError | None = None) -> None:
        self.content = content if content is not None else json.dumps({"lines": [llm_line()]})
        self.error = error
        self.calls = 0

    def complete(self, system: str, user: str, schema: dict[str, Any]) -> Completion:
        self.calls += 1
        if self.error:
            raise self.error
        return Completion(self.content, prompt_tokens=1_500, completion_tokens=400)


@pytest.fixture
def store() -> MemoryStore:
    return MemoryStore()


@pytest.fixture
def fake() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def client(store: MemoryStore, fake: FakeLLM) -> Iterator[TestClient]:
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_llm_client] = lambda: fake
    yield TestClient(app)
    app.dependency_overrides.clear()


def post(client: TestClient, description: str = DESCRIPTION, ip: str = "203.0.113.7") -> httpx.Response:
    res: httpx.Response = client.post(
        "/api/intake", json={"description": description}, headers={"x-forwarded-for": ip}
    )
    return res


# --- LLM output validation ----------------------------------------------------------------


def test_valid_output_becomes_review_lines_with_inferred_fields_marked(client: TestClient) -> None:
    res = post(client)
    assert res.status_code == 200
    line = res.json()["lines"][0]
    assert line["model_id"] == "gpt-4o"
    assert line["requests_per_month"] == 40_000
    # Only what the user wrote is "stated"; everything the model estimated is flagged for review.
    assert "requests_per_month" not in line["inferred"]
    assert "model_id" not in line["inferred"]
    assert {"avg_input_tokens", "avg_output_tokens", "cached_prefix_share"} <= set(line["inferred"])
    assert line["missing"] == []


@pytest.mark.parametrize(
    "content",
    [
        "not json at all",
        '```json\n{"lines": []}\n```',  # markdown-wrapped
        json.dumps({"lines": [llm_line(requests_per_month="lots")]}),  # wrong type
        json.dumps({"lines": [llm_line(task_type="poetry")]}),  # value outside the enum
        json.dumps({"lines": [llm_line(cost_usd=12.0)]}),  # field the schema doesn't allow
        json.dumps({"lines": [{"label": "missing every other field"}]}),
        json.dumps({"workloads": []}),  # wrong top-level key
    ],
)
def test_malformed_output_is_rejected_and_the_user_falls_back_to_the_form(
    client: TestClient, fake: FakeLLM, content: str
) -> None:
    fake.content = content
    res = post(client)
    assert res.status_code == 502
    assert res.json()["detail"]["code"] == "ai_invalid_output"


def test_out_of_range_values_and_unknown_models_are_dropped_for_the_user_to_fill(
    client: TestClient, fake: FakeLLM
) -> None:
    fake.content = json.dumps(
        {
            "lines": [
                llm_line(
                    model_id="gpt-9-ultra",
                    model_mentioned="GPT-9 Ultra",
                    requests_per_month=0,
                    avg_input_tokens=50_000_000,
                    cached_prefix_share=1.7,
                    stated=["model_id", "requests_per_month", "cached_prefix_share", "label", "nonsense"],
                )
            ]
        }
    )
    res = post(client)
    assert res.status_code == 200
    body = res.json()
    line = body["lines"][0]
    assert line["model_id"] is None
    assert line["requests_per_month"] is None
    assert line["avg_input_tokens"] is None
    assert line["cached_prefix_share"] == 0.0
    assert set(line["missing"]) == {"model_id", "requests_per_month", "avg_input_tokens"}
    assert "cached_prefix_share" in line["inferred"]  # replaced by our default, so never "stated"
    assert any("GPT-9 Ultra" in w for w in body["warnings"])


def test_stated_values_must_appear_in_the_users_text() -> None:
    """The model can't mark a converted or invented number as 'stated': we check the text ourselves."""
    description = (
        "Support bot on GPT-4o, about 40k chats a month, 70% of the prompt is shared. "
        "Tags 200k tickets nightly."
    )
    content = json.dumps(
        {
            "lines": [
                llm_line(
                    stated=["model_id", "requests_per_month", "cached_prefix_share", "avg_input_tokens"]
                ),
                llm_line(
                    label="Tagging",
                    model_mentioned="Claude",  # not in the text
                    requests_per_month=6_000_000,  # 200k x 30: converted, not written
                    stated=["model_id", "requests_per_month"],
                ),
            ]
        }
    )
    bot, tagging = parse_extraction(content, load_catalog(), description).lines
    assert "requests_per_month" not in bot.inferred  # "40k" is in the text
    assert "cached_prefix_share" not in bot.inferred  # "70%" is in the text
    assert "model_id" not in bot.inferred  # "GPT-4o" is in the text
    assert "avg_input_tokens" in bot.inferred  # 3,000 was never written
    assert "requests_per_month" in tagging.inferred
    assert "model_id" in tagging.inferred


def test_empty_extraction_returns_a_helpful_warning_not_an_error() -> None:
    result = parse_extraction(json.dumps({"lines": []}), load_catalog())
    assert result.lines == []
    assert "couldn't find an LLM workload" in result.warnings[0]


def test_more_than_twenty_lines_are_truncated() -> None:
    content = json.dumps({"lines": [llm_line(label=f"Job {i}") for i in range(25)]})
    result = parse_extraction(content, load_catalog())
    assert len(result.lines) == 20
    assert any("first 20" in w for w in result.warnings)


def test_parse_extraction_raises_on_invalid_json() -> None:
    with pytest.raises(InvalidOutputError):
        parse_extraction("{", load_catalog())


# --- failures, fallbacks and abuse protection -------------------------------------------------


def test_llm_timeout_falls_back_and_keeps_the_reservation(
    client: TestClient, fake: FakeLLM, store: MemoryStore
) -> None:
    fake.error = LLMError("timeout", "The AI service timed out.", may_have_billed=True)
    res = post(client)
    assert res.status_code == 502
    assert res.json()["detail"]["code"] == "ai_failed"
    assert store.spend(utc_day()) > 0  # we may have been billed, so the budget stays spent


def test_llm_refusal_releases_the_reservation(client: TestClient, fake: FakeLLM, store: MemoryStore) -> None:
    fake.error = LLMError("refused", "The AI service is at its rate limit.", may_have_billed=False)
    assert post(client).status_code == 502
    assert store.spend(utc_day()) == pytest.approx(0.0)


def test_successful_call_settles_to_its_real_cost(client: TestClient, store: MemoryStore) -> None:
    post(client)
    band = load_catalog().models["gpt-oss-120b"].bands[0]
    expected = (1_500 * band.input + 400 * band.output) / 1e6
    assert store.spend(utc_day()) == pytest.approx(expected)


def test_daily_spend_cap_blocks_calls_before_reaching_the_llm(
    client: TestClient, fake: FakeLLM, store: MemoryStore
) -> None:
    store.reserve_spend(utc_day(), 0.9999, cap_usd=1.0)  # today's budget is all but used
    res = post(client)
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "daily_cap_reached"
    assert fake.calls == 0


def test_rate_limit_per_ip(client: TestClient) -> None:
    statuses = [post(client, ip="198.51.100.1").status_code for _ in range(6)]
    assert statuses == [200] * 5 + [429]
    blocked = post(client, ip="198.51.100.1")
    assert int(blocked.headers["retry-after"]) > 0
    assert post(client, ip="198.51.100.2").status_code == 200  # other visitors are unaffected


def test_input_length_is_capped(client: TestClient, fake: FakeLLM) -> None:
    assert post(client, description="x" * 2_001).status_code == 422
    assert post(client, description="too short").status_code == 422
    assert fake.calls == 0


def test_ai_switched_off_returns_unavailable(store: MemoryStore) -> None:
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_llm_client] = lambda: None
    try:
        res = post(TestClient(app))
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "ai_unavailable"


def test_production_without_a_database_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core import store as store_module
    from app.core.config import Settings

    monkeypatch.setattr(
        store_module, "get_settings", lambda: Settings(app_env="production", database_url=None)
    )
    assert store_module.get_store() is None


def test_memory_store_spend_cap_is_never_exceeded() -> None:
    store = MemoryStore()
    day = utc_day()
    accepted = [store.reserve_spend(day, 0.3, cap_usd=1.0) for _ in range(5)]
    assert accepted == [True, True, True, False, False]
    assert store.spend(day) == pytest.approx(0.9)


# --- Groq client and prompt -------------------------------------------------------------------


def test_groq_schema_rejection_is_reported_as_invalid_output(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_post(*args: Any, **kwargs: Any) -> httpx.Response:
        body = {"error": {"code": "json_validate_failed", "message": "does not match the schema"}}
        return httpx.Response(400, json=body)

    monkeypatch.setattr(httpx, "post", fake_post)
    with pytest.raises(LLMError) as info:
        GroqClient("test-key").complete("system", "user", EXTRACTION_JSON_SCHEMA)
    assert info.value.kind == "invalid_output"


def test_json_schema_matches_the_pydantic_model() -> None:
    """Every field the LLM must send is one the validator accepts, and vice versa."""
    item = EXTRACTION_JSON_SCHEMA["properties"]["lines"]["items"]
    pydantic_fields = set(Extraction.model_json_schema()["$defs"]["ExtractedLine"]["properties"])
    assert set(item["properties"]) == pydantic_fields == set(item["required"])


def test_prompts_doc_quotes_the_live_prompt() -> None:
    doc = (ROOT / "PROMPTS.md").read_text(encoding="utf-8")
    assert SYSTEM_PROMPT_TEMPLATE in doc


def test_production_refuses_the_placeholder_ip_salt() -> None:
    from app.core.config import DEV_SALT, Settings

    assert not Settings(app_env="production", ip_hash_salt=DEV_SALT).has_safe_ip_salt
    assert Settings(app_env="production", ip_hash_salt="a-long-random-secret").has_safe_ip_salt
    assert Settings(app_env="development", ip_hash_salt=DEV_SALT).has_safe_ip_salt
