"""Isolated integration check for durable catalog invalidation events."""

import asyncio
import json
import os
import tempfile
from pathlib import Path


class ConnectedRequest:
    headers = {}

    async def is_disconnected(self):
        return False


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="electrochat-realtime-") as directory:
        database = Path(directory) / "realtime.db"
        os.environ["DATABASE_URL"] = f"sqlite:///{database.as_posix()}"
        os.environ["ADMIN_API_KEY"] = "realtime-test-admin"
        os.environ["ADMIN_PASSWORD"] = "realtime-test-password"
        os.environ["GEMINI_API_KEY"] = ""

        from fastapi.testclient import TestClient

        from app.main import app
        from app.database import engine

        try:
            with TestClient(app) as client:
                product = client.get("/products?limit=1").json()[0]
                response = asyncio.run(apply_stream_and_mutation(client, app, product))
                assert response == {"catalog": True, "orders": False}
        finally:
            engine.dispose()

        print("PASS realtime SSE: committed product updates stream a catalog invalidation")


async def apply_stream_and_mutation(client, app, product):
    from app import main as main_module

    stream = await main_module.store_events(ConnectedRequest())
    iterator = stream.body_iterator
    try:
        ready = await anext(iterator)
        assert "event: ready" in ready
        changed = client.put(
            f"/products/{product['id']}",
            headers={"X-Admin-Key": "realtime-test-admin"},
            json={"stock": product["stock"] + 1},
        )
        assert changed.status_code == 200, changed.text
        event = await asyncio.wait_for(anext(iterator), timeout=3)
        assert "event: store_changed" in event, event
        payload = next(line[6:] for line in event.splitlines() if line.startswith("data: "))
        return json.loads(payload)
    finally:
        await iterator.aclose()


if __name__ == "__main__":
    main()
