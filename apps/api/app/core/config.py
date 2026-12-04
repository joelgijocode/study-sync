from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+psycopg://studysync:studysync@localhost:5432/studysync"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    log_level: str = "INFO"

    # Supabase Auth. Projects using asymmetric signing keys are verified through JWKS;
    # projects on the legacy shared secret set SUPABASE_JWT_SECRET (HS256).
    supabase_url: str | None = None
    supabase_jwt_secret: str | None = None
    jwt_audience: str = "authenticated"
    # Optional. Only used server-side to remove the sign-in record when a student deletes their account.
    supabase_service_role_key: str | None = None

    # Local development sign-in, used when no Supabase project is configured. Never in production.
    dev_auth_enabled: bool = False
    dev_jwt_secret: str = "dev-only-secret-change-me-0123456789abcdef"
    dev_jwt_issuer: str = "studysync-dev"

    # AI extraction. Without both values the built-in heuristic extractor is used.
    openai_api_key: str | None = None
    openai_model: str | None = None
    ai_timeout_seconds: float = 25.0
    ai_drafts_per_hour: int = 10

    default_university_id: str = "uw"
    current_term: str = "2027-winter"

    @model_validator(mode="after")
    def _safety(self) -> Settings:
        if self.app_env == "production":
            if self.dev_auth_enabled:
                raise ValueError("DEV_AUTH_ENABLED must be false in production")
            if not (self.supabase_url or self.supabase_jwt_secret):
                raise ValueError("production requires SUPABASE_URL or SUPABASE_JWT_SECRET")
        return self

    @property
    def supabase_issuer(self) -> str | None:
        return f"{self.supabase_url.rstrip('/')}/auth/v1" if self.supabase_url else None

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        if url.startswith("postgres://"):
            url = "postgresql://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
