"""Saved reports, public share pages, preview images and the lead form.

The database is replaced by the in-memory repo and the email provider by a recorder, so these
tests check our own behaviour: what gets stored, what the public sees, and what happens when
the provider fails or someone abuses the form.
"""

from __future__ import annotations

import io
import json
import smtplib
from collections.abc import Iterator
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.store import MemoryStore, get_store
from app.engine.optimizer import optimize_workload
from app.engine.types import Workload
from app.mailer.sender import EmailError, EmailMessage, ResendSender, SmtpSender, get_email_sender
from app.main import app
from app.reports import page
from app.reports.repo import REPORT_ID_LENGTH, MemoryReportRepo, get_report_repo, is_report_id

INDEX_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="description" content="Generic site description" />
    <title>TokenTrim: generic title</title>
  </head>
  <body><div id="root"></div><script type="module" src="/assets/index-abc.js"></script></body>
</html>
"""


def line(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "label": "Support bot",
        "model_id": "gpt-4o",
        "requests_per_month": 40_000,
        "avg_input_tokens": 3_000,
        "avg_output_tokens": 300,
        "task_type": "chat",
        "quality": "good_enough",
        "cached_prefix_share": 0.7,
        "batchable_share": 0.0,
    }
    data.update(overrides)
    return data


BIG_WORKLOAD = {
    "lines": [
        line(),
        line(
            label="Ticket tagger",
            requests_per_month=6_000_000,
            avg_input_tokens=600,
            avg_output_tokens=30,
            task_type="classification",
            quality="cheapest",
            batchable_share=1.0,
        ),
    ]
}
SMALL_WORKLOAD = {"lines": [line(model_id="gpt-4o-mini", requests_per_month=1_000, quality="cheapest")]}


class RecordingSender:
    name = "recording"

    def __init__(self, fail: bool = False) -> None:
        self.sent: list[EmailMessage] = []
        self.fail = fail

    def send(self, message: EmailMessage) -> None:
        if self.fail:
            raise EmailError("provider down", 503)
        self.sent.append(message)


@pytest.fixture
def repo() -> MemoryReportRepo:
    return MemoryReportRepo()


@pytest.fixture
def sender() -> RecordingSender:
    return RecordingSender()


@pytest.fixture
def client(
    repo: MemoryReportRepo, sender: RecordingSender, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    store = MemoryStore()
    app.dependency_overrides[get_report_repo] = lambda: repo
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_email_sender] = lambda: sender
    monkeypatch.setattr(page, "load_index_html", lambda origin: INDEX_HTML)
    yield TestClient(app, base_url="https://tokentrim.test")
    app.dependency_overrides.clear()


def create(client: TestClient, workload: dict[str, Any] = BIG_WORKLOAD) -> dict[str, Any]:
    res = client.post("/api/reports", json=workload)
    assert res.status_code == 201, res.text
    body: dict[str, Any] = res.json()
    return body


def lead(client: TestClient, report_id: str, **overrides: Any) -> httpx.Response:
    body: dict[str, Any] = {"report_id": report_id, "email": "Dev@Example.com", "kind": "save_report"}
    body.update(overrides)
    res: httpx.Response = client.post("/api/leads", json=body)
    return res


# --- Report creation and retrieval -------------------------------------------------------------


def test_report_is_saved_with_the_engine_result_workload_and_pricing_version(
    client: TestClient, repo: MemoryReportRepo
) -> None:
    created = create(client)
    expected = optimize_workload(Workload.model_validate(BIG_WORKLOAD))
    assert created["report"]["totals"] == expected.model_dump(mode="json")["totals"]
    assert created["url"] == f"https://tokentrim.test/r/{created['id']}"

    stored = repo.get_report(created["id"])
    assert stored is not None
    assert stored.pricing_version == expected.pricing_version
    assert stored.workload["lines"][1]["requests_per_month"] == 6_000_000
    assert stored.result["verdict"] == "meterline"

    res = client.get(f"/api/reports/{created['id']}")
    assert res.status_code == 200
    public = res.json()
    assert public["pricing_version"] == expected.pricing_version
    assert public["report"]["totals"] == created["report"]["totals"]
    assert public["workload"]["lines"][0]["model_id"] == "gpt-4o"
    assert res.headers["cache-control"] == "no-store"


def test_report_ids_are_unique_random_and_url_safe(client: TestClient) -> None:
    ids = {create(client, SMALL_WORKLOAD)["id"] for _ in range(15)}
    assert len(ids) == 15
    assert all(len(i) == REPORT_ID_LENGTH and is_report_id(i) for i in ids)


def test_client_supplied_numbers_are_never_stored(client: TestClient) -> None:
    # The endpoint takes a workload only; a forged report body is rejected outright.
    res = client.post("/api/reports", json={**BIG_WORKLOAD, "totals": {"monthly_savings": 1e9}})
    assert res.status_code == 422


@pytest.mark.parametrize("bad_id", ["nope", "aaaaaaaaaaa", "aaaa'--bbbb", "a" * 40])
def test_unknown_or_malformed_report_ids_are_404(client: TestClient, bad_id: str) -> None:
    res = client.get(f"/api/reports/{bad_id}")
    assert res.status_code == 404
    assert res.json()["detail"]["code"] == "report_not_found"


def test_report_creation_is_rate_limited_per_ip(client: TestClient) -> None:
    for _ in range(20):
        create(client, SMALL_WORKLOAD)
    res = client.post("/api/reports", json=SMALL_WORKLOAD)
    assert res.status_code == 429
    assert res.json()["detail"]["code"] == "rate_limited"


def test_saving_is_switched_off_without_storage() -> None:
    app.dependency_overrides[get_report_repo] = lambda: None
    try:
        res = TestClient(app).post("/api/reports", json=SMALL_WORKLOAD)
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "storage_unavailable"


# --- Public privacy ----------------------------------------------------------------------------


def test_public_report_never_contains_email_or_company(client: TestClient) -> None:
    workload = {"lines": [line(label="Acme Corp support bot, ping ops@acme.io")]}
    report_id = create(client, workload)["id"]
    assert lead(client, report_id, company="Acme Corp", email="cto@acme.io").status_code == 200

    for path in (f"/api/reports/{report_id}", f"/r/{report_id}"):
        text = client.get(path).text.lower()
        assert "cto@acme.io" not in text
        assert "acme corp" not in text
        assert "ops@acme.io" not in text
    label = client.get(f"/api/reports/{report_id}").json()["report"]["lines"][0]["label"]
    assert label == "[company] support bot, ping [email]"


# --- Share page and preview image --------------------------------------------------------------


def test_share_page_has_open_graph_and_x_card_tags(client: TestClient) -> None:
    created = create(client)
    res = client.get(f"/r/{created['id']}")
    assert res.status_code == 200
    html = res.text
    savings = f"${created['report']['totals']['monthly_savings']:,.0f}"
    assert f"could save {savings}/month" in html
    assert f'<meta property="og:image" content="https://tokentrim.test/og/{created["id"]}.png" />' in html
    assert '<meta name="twitter:card" content="summary_large_image" />' in html
    assert f'<meta property="og:url" content="https://tokentrim.test/r/{created["id"]}" />' in html
    # The SPA shell is kept (so people get the app) and the generic tags are replaced.
    assert '<script type="module" src="/assets/index-abc.js"></script>' in html
    assert "generic title" not in html and "Generic site description" not in html
    assert html.count("<title>") == 1


def test_share_page_for_unknown_report_is_404_and_noindex(client: TestClient) -> None:
    res = client.get("/r/aaaaaaaaaaa")
    assert res.status_code == 404
    assert 'name="robots" content="noindex"' in res.text
    assert "og:image" not in res.text


def test_share_page_falls_back_when_index_html_is_unavailable(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(page, "load_index_html", lambda origin: None)
    res = client.get(f"/r/{create(client)['id']}")
    assert res.status_code == 200
    assert "og:image" in res.text and "<body>" in res.text


def test_index_html_is_only_fetched_from_our_own_origins() -> None:
    assert page.load_index_html("https://evil.example.com") is None


def test_og_image_is_a_1200x630_png_that_differs_per_report(client: TestClient) -> None:
    big = client.get(f"/og/{create(client)['id']}.png")
    small = client.get(f"/og/{create(client, SMALL_WORKLOAD)['id']}.png")
    for res in (big, small):
        assert res.status_code == 200
        assert res.headers["content-type"] == "image/png"
        assert "immutable" in res.headers["cache-control"]
        assert Image.open(io.BytesIO(res.content)).size == (1200, 630)
    assert big.content != small.content
    assert client.get("/og/aaaaaaaaaaa.png").status_code == 404


# --- Leads --------------------------------------------------------------------------------------


def test_lead_is_stored_and_emailed_with_the_report_link(
    client: TestClient, repo: MemoryReportRepo, sender: RecordingSender
) -> None:
    report_id = create(client)["id"]
    res = lead(client, report_id, company="  Acme  ", role="eng_lead", spend_band="5k_20k")
    assert res.status_code == 200
    assert res.json()["email_status"] == "sent"

    stored = repo.leads[0]
    assert stored.lead.email == "dev@example.com"  # normalised
    assert stored.lead.company == "Acme"
    assert (stored.lead.role, stored.lead.spend_band) == ("eng_lead", "5k_20k")
    assert stored.email_status == "sent"

    (message,) = sender.sent
    assert message.to == "dev@example.com"
    assert f"https://tokentrim.test/r/{report_id}" in message.text
    assert f"https://tokentrim.test/r/{report_id}" in message.html


@pytest.mark.parametrize("kind", ["meterline_call", "price_alert"])
def test_meterline_call_and_price_alert_requests_are_stored_and_confirmed(
    client: TestClient, repo: MemoryReportRepo, sender: RecordingSender, kind: str
) -> None:
    report_id = create(client)["id"]
    res = lead(client, report_id, kind=kind)
    assert res.status_code == 200
    assert repo.leads[0].lead.kind == kind
    assert len(sender.sent) == 1


@pytest.mark.parametrize(
    "overrides",
    [
        {"email": "not-an-email"},
        {"email": "a@b"},
        {"email": "x" * 250 + "@a.io"},
        {"company": "c" * 101},
        {"role": "ceo-of-the-world"},
        {"spend_band": "a lot"},
        {"kind": "newsletter"},
        {"extra_field": 1},
    ],
)
def test_lead_form_rejects_invalid_input(
    client: TestClient, repo: MemoryReportRepo, overrides: dict[str, Any]
) -> None:
    report_id = create(client)["id"]
    assert lead(client, report_id, **overrides).status_code == 422
    assert repo.leads == []


def test_honeypot_submission_looks_fine_but_stores_and_sends_nothing(
    client: TestClient, repo: MemoryReportRepo, sender: RecordingSender
) -> None:
    report_id = create(client)["id"]
    res = lead(client, report_id, website="http://spam.example")
    assert res.status_code == 200
    assert res.json()["email_status"] == "skipped"
    assert repo.leads == [] and sender.sent == []


def test_lead_for_unknown_report_is_404(client: TestClient) -> None:
    assert lead(client, "aaaaaaaaaaa").status_code == 404


def test_lead_form_is_rate_limited_per_ip(client: TestClient) -> None:
    report_id = create(client)["id"]
    for i in range(5):
        assert lead(client, report_id, email=f"user{i}@example.com").status_code == 200
    res = lead(client, report_id, email="user9@example.com")
    assert res.status_code == 429
    assert "Retry-After" in res.headers


def test_same_request_twice_is_not_stored_or_emailed_twice(
    client: TestClient, repo: MemoryReportRepo, sender: RecordingSender
) -> None:
    report_id = create(client)["id"]
    lead(client, report_id)
    second = lead(client, report_id, email="dev@example.com")
    assert second.json()["duplicate"] is True
    assert len(repo.leads) == 1 and len(sender.sent) == 1


def test_one_address_gets_at_most_three_emails_a_day(client: TestClient, sender: RecordingSender) -> None:
    statuses = []
    for _ in range(4):
        report_id = create(client, SMALL_WORKLOAD)["id"]
        statuses.append(lead(client, report_id, email="victim@example.com").json()["email_status"])
    assert statuses == ["sent", "sent", "sent", "limited"]
    assert len(sender.sent) == 3


def test_provider_failure_keeps_the_lead_and_says_so(client: TestClient, repo: MemoryReportRepo) -> None:
    app.dependency_overrides[get_email_sender] = lambda: RecordingSender(fail=True)
    report_id = create(client)["id"]
    res = lead(client, report_id)
    assert res.status_code == 200
    body = res.json()
    assert body["email_status"] == "failed"
    assert body["report_url"].endswith(f"/r/{report_id}")
    assert "couldn't send" in body["message"]
    assert repo.leads[0].email_status == "failed"


def test_without_an_email_provider_leads_are_still_stored(client: TestClient, repo: MemoryReportRepo) -> None:
    app.dependency_overrides[get_email_sender] = lambda: None
    res = lead(client, create(client)["id"])
    assert res.json()["email_status"] == "not_configured"
    assert len(repo.leads) == 1


# --- The Resend adapter -------------------------------------------------------------------------

MESSAGE = EmailMessage(to="dev@example.com", subject="Hi", text="text", html="<p>html</p>")


def test_resend_adapter_sends_the_expected_request() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"id": "email_123"})

    ResendSender("re_test", "TokenTrim <onboarding@resend.dev>", transport=httpx.MockTransport(handler)).send(
        MESSAGE
    )
    (request,) = seen
    assert request.url == "https://api.resend.com/emails"
    assert request.headers["authorization"] == "Bearer re_test"
    body = json.loads(request.content)
    assert body["to"] == ["dev@example.com"] and body["from"] == "TokenTrim <onboarding@resend.dev>"
    assert body["html"] == "<p>html</p>" and body["text"] == "text"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(403, json={"message": "You can only send testing emails to your own email address"}),
        httpx.Response(500, text="oops"),
    ],
)
def test_resend_adapter_raises_on_rejection(response: httpx.Response) -> None:
    sender = ResendSender("re_test", "a@b.co", transport=httpx.MockTransport(lambda request: response))
    with pytest.raises(EmailError) as info:
        sender.send(MESSAGE)
    assert info.value.status == response.status_code


def test_resend_adapter_raises_when_unreachable() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    with pytest.raises(EmailError):
        ResendSender("re_test", "a@b.co", transport=httpx.MockTransport(handler)).send(MESSAGE)


# --- The SMTP adapter (Gmail app password in production) ----------------------------------------


class FakeSMTP:
    """Stands in for smtplib.SMTP_SSL: records the login and the message, or raises on cue."""

    def __init__(self, fail_with: Exception | None = None, refuse: bool = False) -> None:
        self.fail_with = fail_with
        self.refuse = refuse
        self.logins: list[tuple[str, str]] = []
        self.messages: list[Any] = []
        self.opened: tuple[str, int] | None = None

    def factory(self, host: str, port: int, timeout: float, context: Any) -> Any:
        self.opened = (host, port)
        return self

    def __enter__(self) -> FakeSMTP:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def login(self, user: str, password: str) -> None:
        if isinstance(self.fail_with, smtplib.SMTPAuthenticationError):
            raise self.fail_with
        self.logins.append((user, password))

    def send_message(self, message: Any) -> dict[str, Any]:
        if self.fail_with is not None:
            raise self.fail_with
        self.messages.append(message)
        return {message["To"]: (550, b"no such user")} if self.refuse else {}


FAKE_APP_PASSWORD = "abcd efgh ijkl mnop"  # noqa: S105 - a made-up test value


def smtp_sender(fake: FakeSMTP) -> SmtpSender:
    return SmtpSender(
        "smtp.gmail.com", 465, "tokentrim.reports@gmail.com", "apppassword", connect=fake.factory
    )


def test_smtp_adapter_sends_text_and_html_from_the_account_address() -> None:
    fake = FakeSMTP()
    smtp_sender(fake).send(MESSAGE)
    assert fake.opened == ("smtp.gmail.com", 465)
    assert fake.logins == [("tokentrim.reports@gmail.com", "apppassword")]
    (sent,) = fake.messages
    assert sent["From"] == "TokenTrim <tokentrim.reports@gmail.com>"
    assert sent["To"] == "dev@example.com" and sent["Subject"] == "Hi"
    assert sent.get_body(("plain",)).get_content().strip() == "text"
    assert sent.get_body(("html",)).get_content().strip() == "<p>html</p>"


@pytest.mark.parametrize(
    ("fake", "fragment"),
    [
        (FakeSMTP(fail_with=smtplib.SMTPAuthenticationError(535, b"bad credentials")), "login was refused"),
        (FakeSMTP(fail_with=smtplib.SMTPDataError(550, b"daily limit")), "rejected"),
        (FakeSMTP(fail_with=TimeoutError()), "could not reach"),
        (FakeSMTP(refuse=True), "refused the recipient"),
    ],
)
def test_smtp_adapter_turns_every_failure_into_email_error(fake: FakeSMTP, fragment: str) -> None:
    with pytest.raises(EmailError, match=fragment):
        smtp_sender(fake).send(MESSAGE)


def test_smtp_is_chosen_from_settings_and_app_password_spaces_are_removed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core.config import Settings
    from app.mailer import sender as sender_module

    def settings(**values: Any) -> None:
        monkeypatch.setattr(sender_module, "get_settings", lambda: Settings(_env_file=None, **values))

    settings(email_provider="smtp", smtp_username="a@gmail.com", smtp_password=FAKE_APP_PASSWORD)
    chosen = get_email_sender()
    assert isinstance(chosen, SmtpSender)
    assert chosen._password == FAKE_APP_PASSWORD.replace(" ", "")
    settings(email_provider="smtp", smtp_username="a@gmail.com")  # no password: email off
    assert get_email_sender() is None
    settings(email_provider="none", smtp_username="a@gmail.com", smtp_password=FAKE_APP_PASSWORD)
    assert get_email_sender() is None
    settings(email_provider="resend", resend_api_key="re_x")
    assert isinstance(get_email_sender(), ResendSender)
