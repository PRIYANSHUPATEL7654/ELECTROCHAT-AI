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
                json={"conversation_id": conversation["id"], "message": "which one is cheaper?"},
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

        engine.dispose()

        total = len(cases) + 1
        print(f"EVALUATION_SCORE {passed + int(follow_up_ok)}/{total} ({(passed + int(follow_up_ok)) / total:.0%})")
        assert not failures, failures


if __name__ == "__main__":
    main()
