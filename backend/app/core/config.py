from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://reachable:reachable@localhost:5432/reachable"

    # Symmetric key used to encrypt GitHub tokens at rest (Fernet, 32 url-safe b64 bytes).
    # Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    token_encryption_key: str = "CHANGE_ME_32_BYTE_URLSAFE_BASE64_FERNET_KEY="

    # Session/JWT signing for Reachable's own login cookies.
    session_secret_key: str = "CHANGE_ME_DEV_ONLY_SECRET"
    session_token_expire_minutes: int = 60 * 24 * 7

    github_oauth_client_id: str = ""
    github_oauth_client_secret: str = ""
    github_oauth_redirect_uri: str = "http://localhost:8000/api/v1/auth/github/callback"

    frontend_base_url: str = "http://localhost:5173"
    session_cookie_secure: bool = False  # set true once served over HTTPS

    osv_api_base_url: str = "https://api.osv.dev"

    # AI report generation via Google Gemini's free tier (aistudio.google.com) --
    # no paid account needed, unlike Anthropic/OpenAI.
    gemini_api_key: str = ""
    ai_report_model: str = "gemini-2.5-flash"

    sandbox_image_python: str = "reachable-sandbox-python:latest"
    sandbox_image_node: str = "reachable-sandbox-node:latest"
    sandbox_timeout_seconds: int = 300
    sandbox_memory_limit: str = "1g"
    sandbox_cpu_limit: float = 1.0

    cors_allow_origins: list[str] = ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
