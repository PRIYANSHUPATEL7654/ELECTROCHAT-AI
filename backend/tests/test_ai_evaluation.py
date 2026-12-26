"""Small, deterministic evaluation set for the zero-cost assistant baseline."""

import os
import tempfile
from pathlib import Path


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="electrochat-eval-") as directory:
        database = Path(directory) / "evaluation.db"
        os.environ["DATABASE_URL"] = f"sqlite:///{database.as_posix()}"
        os.environ["ADMIN_API_KEY"] = "evaluation-admin-key"
        os.environ["GEMINI_API_KEY"] = ""

        from fastapi.testclient import TestClient
        from app.main import app
        from app.database import engine

        cases = [
            ("show me phones", lambda body: body["products"] and all(p["category"] == "Phones" for p in body["products"])),
            ("show budget laptops under 80000", lambda body: body["products"] and all(p["category"] == "Laptops" and p["price"] <= 80000 for p in body["products"])),
            ("recommend a laptop under 80000 for programming", lambda body: body["products"] and all(p["category"] == "Laptops" and p["price"] <= 80000 for p in body["products"])),
            (
                "tell me the features and specifications of Nova X1 Pro",
                lambda body: (
                    "Nova X1 Pro" in body["answer"]
                    and (
                        "Specifications:" in body["answer"]
                        or "does not contain more structured specifications" in body["answer"]
                    )
                ),
            ),
            ("which headphones are in stock", lambda body: body["products"] and all(p["category"] in {"Headphones", "Earbuds"} and p["stock"] > 0 for p in body["products"])),
        ]

        with TestClient(app) as client:
            passed = 0
            failures = []
            for query, predicate in cases:
                response = client.post("/chat", json={"message": query})
                body = response.json()
                ok = response.status_code == 200 and predicate(body)
                passed += int(ok)
                print(f"EVAL {query!r}: {'PASS' if ok else 'FAIL'}")
                if not ok:
                    print("EVAL_RESPONSE", repr(body).encode("ascii", "backslashreplace").decode())
                    failures.append(query)

            conversation = client.post("/conversations").json()
            first = client.post(
                "/chat",
                json={"conversation_id": conversation["id"], "message": "show me phones"},
            )
            follow_up = client.post(
                "/chat",
                json={"conversation_id": conversation["id"], "message": "which one is cheaper among these phones?"},
            )
            follow_up_ok = (
                first.status_code == 200
                and follow_up.status_code == 200
                and "Orion Note 12 Lite" in follow_up.json()["answer"]
                and "21,999" in follow_up.json()["answer"]
            )
            print(f"EVAL conversational cheaper follow-up: {'PASS' if follow_up_ok else 'FAIL'}")
            if not follow_up_ok:
                failures.append("conversational cheaper follow-up")

            independent_conversation = client.post("/conversations").json()
            client.post(
                "/chat",
                json={"conversation_id": independent_conversation["id"], "message": "show me headphones"},
            )
            independent_turn = client.post(
                "/chat",
                json={"conversation_id": independent_conversation["id"], "message": "show me phones"},
            )
            independent_body = independent_turn.json()
            independent_ok = (
                independent_turn.status_code == 200
                and independent_body["products"]
                and all(product["category"] == "Phones" for product in independent_body["products"])
            )
            print(f"EVAL independent turn ignores prior category: {'PASS' if independent_ok else 'FAIL'}")
            if not independent_ok:
                failures.append("independent turn ignores prior category")

            category_switch = client.post("/conversations").json()
            client.post(
                "/chat",
                json={"conversation_id": category_switch["id"], "message": "show budget laptops"},
            )
            switched = client.post(
                "/chat",
                json={"conversation_id": category_switch["id"], "message": "show me phones"},
            )
            switched_body = switched.json()
            category_switch_ok = (
                switched.status_code == 200
                and switched_body["products"]
                and all(product["category"] == "Phones" for product in switched_body["products"])
            )
            print(f"EVAL category switch laptop -> phones: {'PASS' if category_switch_ok else 'FAIL'}")
            if not category_switch_ok:
                failures.append("category switch laptop -> phones")

            invalid_token = client.post(
                "/chat",
                headers={"Authorization": "Bearer expired-token"},
                json={"message": "show me phones"},
            )
            invalid_token_ok = invalid_token.status_code == 401 and "Invalid or expired token" in invalid_token.json()["detail"]
            print(f"EVAL invalid token rejected safely: {'PASS' if invalid_token_ok else 'FAIL'}")
            if not invalid_token_ok:
                failures.append("invalid token rejected safely")

            multi_intent = client.post(
                "/chat",
                json={"message": "show highest priced laptops and lowest priced phones"},
            )
            multi_body = multi_intent.json()
            multi_categories = {product["category"] for product in multi_body.get("products", [])}
            multi_intent_ok = (
                multi_intent.status_code == 200
                and {"Laptops", "Phones"}.issubset(multi_categories)
                and "highest price first" in multi_body["answer"]
                and "lowest price first" in multi_body["answer"]
            )
            print(f"EVAL multi-intent laptop + phone pricing: {'PASS' if multi_intent_ok else 'FAIL'}")
            if not multi_intent_ok:
                failures.append("multi-intent laptop + phone pricing")

            complex_multi_intent = client.post(
                "/chat",
                json={
                    "message": (
                        "now show me the highest priced phone, lowest priced laptop, "
                        "mid range watch, best camera and highest capacity power bank "
                        "having lowest price"
                    )
                },
            )
            complex_body = complex_multi_intent.json()
            complex_products = complex_body.get("products", [])
            complex_categories = {product["category"] for product in complex_products}
            complex_names = {product["name"] for product in complex_products}
            complex_multi_intent_ok = (
                complex_multi_intent.status_code == 200
                and {"Phones", "Laptops", "Smartwatches", "Cameras", "Accessories"}.issubset(complex_categories)
                and "PixelPeak Ultra" in complex_names
                and "ThinkLite 15" in complex_names
                and "UrbanWatch 2" in complex_names
                and "PowerBank Pro 20K" in complex_names
            )
            print(f"EVAL complex five-category request: {'PASS' if complex_multi_intent_ok else 'FAIL'}")
            if not complex_multi_intent_ok:
                failures.append("complex five-category request")

            broad_product_request = client.post(
                "/chat",
                json={
                    "message": (
                        "now show me cheapest phone with largest battery, give me best "
                        "powerbank in low range, also give me best quality tv and then "
                        "also give me the best speaker in terms of hearing quality, "
                        "also give me best watch which can connect to any phone"
                    )
                },
            )
            broad_body = broad_product_request.json()
            broad_categories = {product["category"] for product in broad_body.get("products", [])}
            broad_request_ok = (
                broad_product_request.status_code == 200
                and {"Phones", "Accessories", "Televisions", "Speakers", "Smartwatches"}.issubset(broad_categories)
                and "largest stated capacity" in broad_body["answer"]
                and "Aura Cinema 65" in {product["name"] for product in broad_body["products"]}
                and "Tempo Wave" in {product["name"] for product in broad_body["products"]}
                and "PowerBank Slim 10K" in {product["name"] for product in broad_body["products"]}
                and "cannot verify that a watch connects to every phone" in broad_body["answer"]
            )
            print(f"EVAL five-category natural language request: {'PASS' if broad_request_ok else 'FAIL'}")
            if not broad_request_ok:
                print("EVAL_RESPONSE", repr(broad_body).encode("ascii", "backslashreplace").decode())
                failures.append("five-category natural language request")

            explicit_category_follow_up = client.post("/conversations").json()
            first_cheapest = client.post(
                "/chat",
                json={
                    "conversation_id": explicit_category_follow_up["id"],
                    "message": "show me cheapest products from all categories",
                },
            )
            second_cheapest = client.post(
                "/chat",
                json={
                    "conversation_id": explicit_category_follow_up["id"],
                    "message": "show me cheapest phone and costliest laptop",
                },
            )
            second_body = second_cheapest.json()
            second_categories = {product["category"] for product in second_body.get("products", [])}
            category_follow_up_ok = (
                first_cheapest.status_code == 200
                and len({product["category"] for product in first_cheapest.json().get("products", [])}) >= 7
                and second_cheapest.status_code == 200
                and {"Phones", "Laptops"}.issubset(second_categories)
                and "ClearCall TWS" not in second_body["answer"]
            )
            print(f"EVAL explicit category follow-up overrides prior cheapest cards: {'PASS' if category_follow_up_ok else 'FAIL'}")
            if not category_follow_up_ok:
                failures.append("explicit category follow-up overrides prior cheapest cards")

        engine.dispose()

        total = len(cases) + 7
        score = passed + int(follow_up_ok) + int(independent_ok) + int(category_switch_ok) + int(invalid_token_ok) + int(multi_intent_ok) + int(complex_multi_intent_ok) + int(category_follow_up_ok)
        print(f"EVALUATION_SCORE {score}/{total} ({score / total:.0%})")
        assert not failures, failures


if __name__ == "__main__":
    main()
