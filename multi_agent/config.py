from functools import lru_cache
from urllib.parse import urlparse
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

    app_name: str = "Local Multi-Agent Story Platform"
    environment: str = "development"

    database_path: str = "./data/app.db"
    logs_dir: str = "/logs/conversations"

    oidc_issuer: str
    oidc_jwks_url: str
    oidc_audience: str | None = None
    oidc_algorithms: str = "RS256"
    oidc_jwks_cache_ttl_seconds: int = 300

    lm_studio_url: str = "http://localhost:1234/v1/chat/completions"
    lm_studio_model: str = "mistral"
    lm_studio_temperature: float = 0.7
    lm_studio_timeout_seconds: int = 60
    lm_studio_max_tokens: int = 300

    max_rewrite_attempts: int = 0

    @property
    def oidc_algorithms_list(self) -> list[str]:
        return [item.strip() for item in self.oidc_algorithms.split(",") if item.strip()]

    @field_validator("oidc_algorithms")
    @classmethod
    def normalize_algorithms(cls, value: str) -> str:
        normalized = ",".join(item.strip() for item in value.split(",") if item.strip())
        if not normalized:
            raise ValueError("OIDC_ALGORITHMS must contain at least one algorithm.")
        return normalized

    @field_validator("lm_studio_url")
    @classmethod
    def enforce_local_lm_url(cls, value: str) -> str:
        expected = "http://localhost:1234/v1/chat/completions"
        if value.strip() != expected:
            raise ValueError(f"LM Studio URL must be exactly {expected}")
        return value

    @field_validator("oidc_jwks_url")
    @classmethod
    def enforce_local_oidc_jwks(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("OIDC_JWKS_URL must point to a local host.")
        return value

    @field_validator("oidc_issuer")
    @classmethod
    def enforce_local_oidc_issuer(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("OIDC_ISSUER must point to a local host.")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
