"""Runtime configuration, read from environment variables (never from the repo)."""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
#: Placeholder salt for local development. A known salt makes IP hashes reversible (IPv4 is only
#: 2^32 values), so production refuses to hash IPs with it.
DEV_SALT = "dev-only-salt-change-me"


class Settings(BaseSettings):
    # backend/.env, wherever the process starts from. Real environment variables take priority.
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = Field(default="development", description="development | test | production")
    public_base_url: str = Field(default="http://localhost:5173")
    #: Vercel's Neon integration names the variable after the project prefix chosen when the
    #: database is connected; this project's connection uses TOKEN_TRIM_.
    database_url: str | None = Field(
        default=None, validation_alias=AliasChoices("DATABASE_URL", "TOKEN_TRIM_DATABASE_URL")
    )
    groq_api_key: str | None = None
    #: Transactional email. "resend" sends through Resend when RESEND_API_KEY is set; "none" stores
    #: leads without sending. The sender address must be allowed by the provider: Resend's shared
    #: onboarding@resend.dev only delivers to the Resend account's own address until a domain is verified.
    email_provider: str = Field(default="resend", description="resend | none")
    resend_api_key: str | None = None
    email_from: str = Field(default="TokenTrim <onboarding@resend.dev>")
    #: Stay under the provider's free daily quota (Resend: 100/day); leads are still stored past it.
    email_daily_cap: int = Field(default=80, ge=0, le=1000)
    ip_hash_salt: str = Field(default=DEV_SALT)
    llm_daily_cap_usd: float = Field(default=1.0, ge=0, le=5)
    #: Turn the AI intake off without a deploy; the manual form keeps working.
    ai_intake_enabled: bool = True
    #: Verify TLS against the OS certificate store instead of certifi (machines behind TLS inspection).
    http_system_certs: bool = False

    @property
    def is_production(self) -> bool:
        # Tolerates values typed into a dashboard as "Production", ' production' or '"production"'.
        return self.app_env.strip().strip("\"'").strip().lower() == "production"

    @property
    def ip_salt_is_placeholder(self) -> bool:
        return self.ip_hash_salt in (DEV_SALT, "change-me", "")

    @property
    def has_safe_ip_salt(self) -> bool:
        return not self.is_production or not self.ip_salt_is_placeholder


@lru_cache
def get_settings() -> Settings:
    return Settings()
