"""Production configuration guard checks without opening any external connection."""

from app.config import Settings, validate_runtime_config


def main() -> None:
    unsafe = Settings(
        environment="production",
        database_url="sqlite:///./unsafe.db",
        admin_api_key="change-this-admin-key",
        auth_secret="local-development-auth-secret-change-me",
        cors_allowed_origins="*",
        rate_limit_enabled=False,
    )
    try:
        validate_runtime_config(unsafe)
    except RuntimeError as error:
        assert "durable production database" in str(error)
        assert "CORS_ALLOWED_ORIGINS" in str(error)
    else:
        raise AssertionError("Unsafe production configuration was accepted")

    safe = Settings(
        environment="production",
        database_url="postgresql+psycopg://db.internal/electrochat",
        admin_api_key="a-long-private-admin-key",
        auth_secret="a-long-private-auth-secret",
        cors_allowed_origins="https://store.example",
        rate_limit_enabled=True,
    )
    validate_runtime_config(safe)
    print("CONFIG_VALIDATION PASS")


if __name__ == "__main__":
    main()
