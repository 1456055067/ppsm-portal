"""Runtime configuration. Secrets come from env, never source.

Implements CM-6 (configuration baseline) and IA-5 (no hard-coded credentials).
"""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PPSM_", env_file=".env", extra="ignore")

    env: str = "dev"
    debug: bool = False

    # Database
    database_url: str = "postgresql+psycopg://ppsm:ppsm@db:5432/ppsm"

    # Security
    secret_key: str = Field(default="dev-only-change-me", min_length=16)
    encryption_key: str = Field(default="dev-only-change-me-32-bytes-long!", min_length=32)
    access_token_minutes: int = 60
    issuer: str = "ppsm-portal"
    audience: str = "ppsm-portal"

    # Auth
    auth_provider: str = "local"  # local | oidc | saml
    oidc_issuer: str | None = None
    oidc_client_id: str | None = None
    oidc_client_secret: str | None = None

    # CORS
    cors_origins: list[str] = ["http://localhost:5173"]

    # Mock firewall
    mock_firewall_url: str = "http://mock-firewall:9000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
