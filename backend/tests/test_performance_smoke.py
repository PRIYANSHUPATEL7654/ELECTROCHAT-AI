"""Small repeatable local latency benchmark; not a production load test."""

import os
import tempfile
import time
from pathlib import Path


def percentile(values, fraction):
    ordered = sorted(values)
    index = min(len(ordered) - 1, round((len(ordered) - 1) * fraction))
    return ordered[index]


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="electrochat-performance-") as directory:
        os.environ["DATABASE_URL"] = f"sqlite:///{(Path(directory) / 'performance.db').as_posix()}"
        os.environ["ADMIN_API_KEY"] = "performance-admin-key"
        os.environ["GEMINI_API_KEY"] = ""

        from fastapi.testclient import TestClient
        from app.config import settings
        from app.main import app
        from app.database import engine
        from app import main as main_module

        old_rate_limit = settings.rate_limit_enabled
        settings.rate_limit_enabled = False
        main_module._rate_limit_buckets.clear()
        durations = []
        try:
            with TestClient(app) as client:
                for _ in range(30):
                    started = time.perf_counter()
                    response = client.post(
                        "/chat",
                        json={"message": "show phones in stock"},
                    )
                    durations.append((time.perf_counter() - started) * 1000)
                    assert response.status_code == 200
        finally:
            settings.rate_limit_enabled = old_rate_limit
            engine.dispose()

    p50 = percentile(durations, 0.50)
    p95 = percentile(durations, 0.95)
    maximum = max(durations)
    print(f"PERFORMANCE_CHAT_REQUESTS {len(durations)}")
    print(f"PERFORMANCE_CHAT_P50_MS {p50:.2f}")
    print(f"PERFORMANCE_CHAT_P95_MS {p95:.2f}")
    print(f"PERFORMANCE_CHAT_MAX_MS {maximum:.2f}")


if __name__ == "__main__":
    main()
