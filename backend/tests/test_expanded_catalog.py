"""Run with python -m tests.test_expanded_catalog from backend."""
import os
import tempfile
from pathlib import Path


def main():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(DATABASE_URL=f"sqlite:///{Path(folder).as_posix()}/test.db",
                          GEMINI_API_KEY="", ENVIRONMENT="test", AUTOMATION_ENABLED="false")
        from fastapi.testclient import TestClient
        from sqlalchemy import delete
        from app.database import SessionLocal, engine
        from app.main import app
        from app.models import Product
        from app.seed import seed_products
        from app.collection import COLLECTION
        from app.ai import execute_tool

        with TestClient(app) as client:
            with SessionLocal() as db:
                # Simulate the previous release, including a stock edit.
                db.execute(delete(Product).where(Product.id > 50))
                db.get(Product, 1).stock = 3
                db.commit()
                seed_products(db)
                seed_products(db)
                assert db.get(Product, 1).stock == 3
                tool = execute_tool(db, "search_products", {"category": "TVs"}, "show monitors and TVs")
                assert {p["category"] for p in tool["products"]} == {"Televisions"}
            rows = client.get("/products").json()
            assert len(rows) == len({p["name"] for p in rows}) == 82
            assert all(len(p["specifications"]) == 3 for p in rows[50:])

            def ask(text):
                response = client.post("/chat", json={"message": text})
                assert response.status_code == 200, text
                return response.json()["products"]

            for category, aliases, _, _ in COLLECTION:
                expected = [p for p in rows if p["category"] == category]
                assert len(expected) == 4
                for term in [category, aliases[0]]:
                    results = ask(f"show me cheapest {term}")
                    assert results and results[0]["price"] == min(p["price"] for p in expected), term
                    assert all(p["category"] == category for p in results), term
            mixed = ask("cheapest tablet and most expensive monitor and cheapest TV")
            assert {p["name"] for p in mixed} >= {"Luma Tab Mini", "Vista Wide 34", "CineGlow 32"}
            assert len({p["category"] for p in ask("cheapest products from all categories")}) == 15
            assert {p["name"] for p in ask("speakers under 4000")} == {"Tempo Dot", "Tempo Wave"}
            assert {p["category"] for p in ask("laptops with SSD storage")} == {"Laptops"}
            print("PASS: upgrade, restart, 82 products, 15 categories, 20 chat queries and tool routing")
        engine.dispose()


if __name__ == "__main__":
    main()
