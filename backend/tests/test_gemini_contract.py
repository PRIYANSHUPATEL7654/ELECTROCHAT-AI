"""No-network contract test for the supported Gemini interactions API."""

from types import SimpleNamespace


def main() -> None:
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
    ai.genai.Client = lambda api_key: FakeClient()
    ai.settings.gemini_api_key = "test-only-no-network-key"

    try:
        answer, product_ids = ai.ask_gemini("show me phones")
    finally:
        ai.genai.Client = original_client
        ai.settings.gemini_api_key = original_key

    assert answer == "Grounded test response."
    assert product_ids == []
    assert len(calls) == 1
    assert "automatic_continuation" not in calls[0]
    print("GEMINI_CONTRACT PASS")


if __name__ == "__main__":
    main()
