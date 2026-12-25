"""Small concurrent local smoke test; not a production load test."""

import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="electrochat-concurrency-") as directory:
        os.environ["DATABASE_URL"] = f"sqlite:///{(Path(directory) / 'concurrency.db').as_posix()}"
        os.environ["ADMIN_API_KEY"] = "concurrency-admin-key"
        os.environ["GEMINI_API_KEY"] = ""

        from fastapi.testclient import TestClient
        from app.config import settings
        from app.database import engine
        from app import main as main_module

        old_rate_limit = settings.rate_limit_enabled
        settings.rate_limit_enabled = False
        main_module._rate_limit_buckets.clear()

        try:
            with TestClient(main_module.app) as client:
                def request_once(index):
                    health = client.get("/health")
                    products = client.get("/products?limit=5&offset=0")
                    chat = client.post("/chat", json={"message": "show phones in stock"})
                    return index, health.status_code, products.status_code, chat.status_code

                with ThreadPoolExecutor(max_workers=8) as pool:
                    results = list(pool.map(request_once, range(16)))
        finally:
            settings.rate_limit_enabled = old_rate_limit
            engine.dispose()

    assert len(results) == 16
    print("CONCURRENCY_RESULTS", sorted(results))
    assert all(statuses == [200, 200, 200] for _, *statuses in results)
    print("CONCURRENCY_SMOKE PASS requests=16 workers=8")


if __name__ == "__main__":
    main()
