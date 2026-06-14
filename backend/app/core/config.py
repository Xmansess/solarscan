"""Application settings, loaded from environment (prefix ``SOLARSCAN_``)."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SOLARSCAN_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = "postgresql+asyncpg://solarscan:solarscan@localhost:5432/solarscan"
    test_database_url: str | None = None
    db_echo: bool = False

    # Auth
    auth_mode: str = "stub"  # "stub" | "oidc"
    jwt_secret: str = "dev-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"
    session_window_days: int = 14

    # OIDC (used when auth_mode == "oidc")
    oidc_issuer: str | None = None
    oidc_audience: str | None = None
    oidc_jwks_url: str | None = None

    # HTTP
    cors_origins: list[str] = ["http://localhost:5173"]

    # Meta
    app_version: str = "1.0.0"

    @property
    def effective_test_database_url(self) -> str:
        """Test DB URL, derived from ``database_url`` by appending ``_test`` if unset."""
        if self.test_database_url:
            return self.test_database_url
        url = self.database_url
        base, _, dbname = url.rpartition("/")
        return f"{base}/{dbname}_test"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
