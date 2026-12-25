"""Dependency-free authentication and token integrity checks."""

from types import SimpleNamespace

from app import auth
from app.config import settings


def main() -> None:
    password = "correct-horse-battery"
    encoded = auth.hash_password(password)
    assert encoded.startswith("scrypt$")
    assert auth.verify_password(password, encoded)
    assert not auth.verify_password("wrong-password", encoded)

    customer = SimpleNamespace(id=7, email="customer@example.com", role="customer")
    token = auth.create_access_token(customer)
    payload = auth.decode_access_token(token)
    assert payload and payload["sub"] == "7" and payload["role"] == "customer"

    encoded_part, signature = token.split(".", 1)
    tampered = f"{encoded_part[:-1]}{'A' if encoded_part[-1] != 'A' else 'B'}.{signature}"
    assert auth.decode_access_token(tampered) is None

    original_minutes = settings.auth_token_minutes
    settings.auth_token_minutes = -1
    try:
        expired = auth.create_access_token(customer)
        assert auth.decode_access_token(expired) is None
    finally:
        settings.auth_token_minutes = original_minutes

    admin_token = auth.create_admin_access_token()
    admin_payload = auth.decode_access_token(admin_token)
    assert admin_payload and admin_payload["sub"] == "admin"
    assert admin_payload["role"] == "admin"

    print("AUTH_SECURITY PASS")


if __name__ == "__main__":
    main()
