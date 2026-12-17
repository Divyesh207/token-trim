from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok_and_version() -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"] == "0.1.0"
    # Presence flags only: every config value is a boolean, so no secret can leak through here.
    assert set(body["config"]) == {"production", "database", "groq_key", "ip_salt_set", "ai_intake_enabled"}
    assert all(isinstance(v, bool) for v in body["config"].values())


def test_unknown_api_route_is_404() -> None:
    assert client.get("/api/does-not-exist").status_code == 404
