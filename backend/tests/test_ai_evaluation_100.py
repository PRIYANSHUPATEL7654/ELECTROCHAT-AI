"""100-case deterministic evaluation set for the grounded catalog assistant."""

import os
import tempfile
from pathlib import Path


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="electrochat-eval100-") as directory:
        os.environ["DATABASE_URL"] = f"sqlite:///{(Path(directory) / 'evaluation.db').as_posix()}"
        os.environ["ADMIN_API_KEY"] = "evaluation-admin-key"
        os.environ["GEMINI_API_KEY"] = ""

        from fastapi.testclient import TestClient
        from app import main as main_module
        from app.config import settings
        from app.database import engine
        from app.main import app

        categories = ["phones", "laptops", "headphones", "earbuds", "smartwatches", "cameras", "accessories"]
        products = [
            "Nova X1 5G", "Nova X1 Pro", "PixelPeak A2", "PixelPeak Ultra", "Orion Note 12",
            "Orion Note 12 Lite", "Zenith Fold Mini", "Volt S20", "AeroBook 14", "AeroBook 15 Creator",
            "ThinkLite 14", "ThinkLite 15", "CodeForge Pro", "CodeForge Air", "GameCore 16",
            "GameCore 15", "StudioBook OLED", "TravelMate 13", "BassFlow 700", "QuietSpace Max",
            "StudioMonitor H1", "TravelBeats 2", "SoundArc 360", "Pulse Buds Pro", "Pulse Buds Lite",
            "AirLoop 3", "ClearCall TWS", "RunnerPods Sport", "TimeTrack S5", "TimeTrack Active",
            "UrbanWatch 2", "KidsWatch Connect", "FitBand Neo", "Lumina Mirrorless M50", "Lumina VlogCam",
            "TrailShot Action 6", "ProLens 50 Prime", "SnapMini Gimbal", "ChargeHub 65W", "ChargeHub 100W",
            "PowerBank Pro 20K", "PowerBank Slim 10K", "KeyBoard MX Wireless", "ClickMaster Ergo",
            "VisionDock 4K", "ShieldGlass Pro", "DeskSound Mini", "StreamMic USB", "Nova Edge 5G", "HomeHub Display",
        ]

        cases = []
        cases.extend((f"show me {category}", "category", category.title()) for category in categories)
        cases.extend((f"which {category} are in stock", "stock", category.title()) for category in categories)
        for category, budget in [("phones", 40000), ("laptops", 80000), ("headphones", 20000), ("earbuds", 10000), ("smartwatches", 15000), ("cameras", 40000), ("accessories", 7000)]:
            cases.append((f"find {category} under {budget}", "budget", (category.title(), budget)))
        cases.extend((f"recommend a {category} for everyday use", "recommendation", category.title()) for category in categories)
        cases.extend((f"tell me the features of {product}", "detail", product) for product in products)
        cases.extend((f"is {product} available right now", "availability", product) for product in products[:22])

        assert len(cases) == 100, len(cases)
        old_limit = settings.rate_limit_per_minute
        old_gemini_key = settings.gemini_api_key
        settings.gemini_api_key = None
        settings.rate_limit_per_minute = 1000
        main_module._rate_limit_buckets.clear()
        passed = 0

        try:
            with TestClient(app) as client:
                for query, kind, expected in cases:
                    response = client.post("/chat", json={"message": query})
                    body = response.json()
                    answer = body.get("answer", "")
                    result_products = body.get("products", [])
                    ok = response.status_code == 200

                    if ok and kind == "category":
                        ok = bool(result_products) and all(p["category"] == expected for p in result_products)
                    elif ok and kind == "stock":
                        ok = bool(result_products) and all(p["category"] == expected and p["stock"] > 0 for p in result_products)
                    elif ok and kind == "budget":
                        category, budget = expected
                        ok = bool(result_products) and all(p["category"] == category and p["price"] <= budget for p in result_products)
                    elif ok and kind == "recommendation":
                        ok = bool(result_products) and all(p["category"] == expected for p in result_products)
                    elif ok and kind == "detail":
                        ok = expected in answer
                    elif ok and kind == "availability":
                        ok = expected in answer and "stock" in answer.lower()

                    passed += int(ok)
                    if not ok:
                        print(f"EVAL100 FAIL {kind}: {query} -> {answer}")
                    assert ok, query
        finally:
            settings.rate_limit_per_minute = old_limit
            settings.gemini_api_key = old_gemini_key
            main_module._rate_limit_buckets.clear()
            engine.dispose()

        print(f"EVALUATION_100_SCORE {passed}/{len(cases)} ({passed / len(cases):.0%})")


if __name__ == "__main__":
    main()
