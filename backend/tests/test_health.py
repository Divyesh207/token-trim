import pytest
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
    assert set(body["config"]) == {
        "production",
        "database",
        "groq_key",
        "ip_salt_set",
        "ai_intake_enabled",
        "email",
    }
    assert all(isinstance(v, bool) for v in body["config"].values())


def test_unknown_api_route_is_404() -> None:
    assert client.get("/api/does-not-exist").status_code == 404


def test_database_url_is_read_from_the_vercel_neon_prefixed_name(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import Settings

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("TOKEN_TRIM_DATABASE_URL", "postgresql://u:p@example.neon.tech/db")
    assert Settings(_env_file=None).database_url == "postgresql://u:p@example.neon.tech/db"


@pytest.mark.parametrize("value", ["production", "Production", " production\n", '"production"'])
def test_app_env_production_tolerates_dashboard_typing(value: str) -> None:
    from app.core.config import Settings

    assert Settings(_env_file=None, app_env=value).is_production
    assert not Settings(_env_file=None, app_env="development").is_production
