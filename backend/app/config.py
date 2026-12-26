from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    environment: str = "development"
    database_url: str = "sqlite:///./electronics_store.db"
    admin_api_key: str = "change-this-admin-key"
    admin_password: str | None = None
    auth_secret: str = "local-development-auth-secret-change-me"
    auth_token_minutes: int = 60
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    automation_enabled: bool = False
    automation_interval_seconds: int = 3600
    automation_max_attempts: int = 3
    automation_retry_backoff_seconds: float = 0.0
    rate_limit_enabled: bool = True
    rate_limit_per_minute: int = 60
    cors_allowed_origins: str = "http://localhost:5174,http://127.0.0.1:5174,http://localhost:8080,http://127.0.0.1:8080"
    security_headers_enabled: bool = True
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()


def validate_runtime_config(candidate: Settings | None = None) -> None:
    """Fail fast on unsafe production combinations while keeping local defaults simple."""
    active = candidate or settings
    if active.environment.lower() != "production":
        return

    errors = []
    if active.database_url.lower().startswith("sqlite"):
        errors.append("DATABASE_URL must use a durable production database")
    if active.admin_api_key in {"", "change-this-admin-key"}:
        errors.append("ADMIN_API_KEY must be replaced in production")
    if active.auth_secret in {"", "local-development-auth-secret-change-me"}:
        errors.append("AUTH_SECRET must be replaced in production")
    if "*" in {origin.strip() for origin in active.cors_allowed_origins.split(",")}:
        errors.append("CORS_ALLOWED_ORIGINS cannot contain '*' in production")
    if not active.rate_limit_enabled:
        errors.append("RATE_LIMIT_ENABLED must remain enabled in production")
    if errors:
        raise RuntimeError("Invalid production configuration: " + "; ".join(errors))
