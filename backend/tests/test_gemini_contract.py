"""No-network contract test for the supported Gemini interactions API."""

import os
from types import SimpleNamespace


def main() -> None:
    os.environ.update(DATABASE_URL="sqlite:///unused.db", GEMINI_API_KEY="")
    from app import ai

    calls: list[dict] = []

    class FakeInteractions:
        def create(self, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(
                id="fake-interaction",
                steps=[],
                output_text="Grounded test response.",
            )

    class FakeClient:
        interactions = FakeInteractions()

    original_client = ai.genai.Client
    original_key = ai.settings.gemini_api_key
    def fake_client(*, api_key, http_options):
        assert api_key == "test-only-no-network-key"
        assert http_options.timeout == ai.GEMINI_TIMEOUT_SECONDS * 1000
        assert http_options.retry_options.attempts == 1
        return FakeClient()

    ai.genai.Client = fake_client
    ai.settings.gemini_api_key = "test-only-no-network-key"

    try:
        answer, product_ids = ai.ask_gemini("show me phones")
    finally:
        ai.genai.Client = original_client
        ai.settings.gemini_api_key = original_key

    assert answer == "Grounded test response."
    assert product_ids == []
    assert len(calls) == 1
    assert "Televisions" in calls[0]["input"] and "Tablets" in calls[0]["input"]
    assert "automatic_continuation" not in calls[0]
    print("GEMINI_CONTRACT PASS")


if __name__ == "__main__":
    main()
