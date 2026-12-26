"""Isolated API smoke test for the foundation milestone."""

import os
import base64
import io
import tempfile
import zipfile
from pathlib import Path


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="electrochat-smoke-") as directory:
        database = Path(directory) / "smoke.db"
        os.environ["DATABASE_URL"] = f"sqlite:///{database.as_posix()}"
        os.environ["ADMIN_API_KEY"] = "test-admin-key"
        os.environ["ADMIN_PASSWORD"] = "test-admin-password-2026"
        os.environ["GEMINI_API_KEY"] = ""

        from fastapi.testclient import TestClient

        from app.main import app
        from app.database import engine
        from app import main as main_module
        from app.config import settings

        with TestClient(app) as client:
            health = client.get("/health")
            ready = client.get("/ready", headers={"X-Request-ID": "smoke-ready-001"})
            cors_health = client.get(
                "/health",
                headers={"Origin": "http://localhost:5174"},
            )
            cors_blocked = client.get(
                "/health",
                headers={"Origin": "https://unapproved.example"},
            )
            products = client.get("/products")
            paged_products = client.get("/products?limit=3&offset=2")
            chat = client.post(
                "/chat",
                json={"message": "show budget laptops in stock"},
            )
            conversation = client.post("/conversations")
            first_turn = client.post(
                "/chat",
                json={
                    "conversation_id": conversation.json()["id"],
                    "message": "Show me phones",
                },
            )
            follow_up = client.post(
                "/chat",
                json={
                    "conversation_id": conversation.json()["id"],
                    "message": "Which one is cheaper among these phones?",
                },
            )
            conversation_read = client.get(
                f"/conversations/{conversation.json()['id']}"
            )
            detail_chat = client.post(
                "/chat",
                json={"message": "Tell me the features and specifications of Nova X1 Pro"},
            )
            recommendation_chat = client.post(
                "/chat",
                json={"message": "Recommend a laptop under 80000 for programming"},
            )
            comparison = client.post(
                "/products/compare",
                json={"product_ids": [9, 10], "use_case": "programming"},
            )
            document = client.post(
                "/knowledge/documents",
                headers={"X-Admin-Key": "test-admin-key"},
                json={
                    "title": "Nova X1 Pro Setup Guide",
                    "content": "The Nova X1 Pro setup guide recommends charging the phone before first use and enabling system updates during setup.",
                    "source_type": "synthetic_demo_manual",
                    "product_id": 2,
                },
            )
            docx_buffer = io.BytesIO()
            with zipfile.ZipFile(docx_buffer, "w") as archive:
                archive.writestr(
                    "word/document.xml",
                    "<document><body><p>Nova X1 Pro warranty guide and setup instructions.</p></body></document>",
                )
            uploaded_docx = client.post(
                "/knowledge/files",
                headers={"X-Admin-Key": "test-admin-key"},
                json={
                    "filename": "nova-guide.docx",
                    "content_base64": base64.b64encode(docx_buffer.getvalue()).decode(),
                    "product_id": 2,
                },
            )
            uploaded_pdf = client.post(
                "/knowledge/files",
                headers={"X-Admin-Key": "test-admin-key"},
                json={
                    "filename": "warranty.pdf",
                    "content_base64": base64.b64encode(
                        b"%PDF-1.4 (Nova warranty coverage and setup policy.)"
                    ).decode(),
                },
            )
            retrieval = client.post(
                "/knowledge/retrieve",
                json={"query": "Nova X1 Pro setup updates", "product_id": 2},
            )
            rag_chat = client.post(
                "/chat",
                json={"message": "What does the Nova X1 Pro setup guide say about updates?"},
            )
            low_stock_job = client.post("/automation/low-stock/run", headers={"X-Admin-Key": "test-admin-key"})
            jobs = client.get("/automation/jobs", headers={"X-Admin-Key": "test-admin-key"})
            scheduler_status = client.get("/automation/scheduler/status", headers={"X-Admin-Key": "test-admin-key"})
            audit_events = client.get("/audit/events", headers={"X-Admin-Key": "test-admin-key"})
            notification_events = client.get("/notifications/events", headers={"X-Admin-Key": "test-admin-key"})
            analytics = client.get("/analytics/overview", headers={"X-Admin-Key": "test-admin-key"})
            created = client.post(
                "/products",
                headers={"X-Admin-Key": "test-admin-key"},
                json={
                    "name": "Test Knowledge Laptop",
                    "description": "A sufficiently detailed test product description",
                    "price": 50000,
                    "category": "Laptops",
                    "stock": 3,
                    "image_url": "https://example.com/laptop.jpg",
                    "brand": "DemoBrand",
                    "model": "KB-1",
                    "specifications": {"ram": "16GB", "storage": "512GB SSD"},
                    "features": ["backlit keyboard"],
                    "metadata": {"source": "test"},
                },
            )
            unauthorized_create = client.post(
                "/products",
                json={
                    "name": "Unauthorized Product",
                    "description": "This request must not create a catalog item",
                    "price": 100,
                    "category": "Accessories",
                    "stock": 1,
                    "image_url": "https://example.com/nope.jpg",
                },
            )
            updated = client.put(
                f"/products/{created.json()['id']}",
                headers={"X-Admin-Key": "test-admin-key"},
                json={
                    "brand": "UpdatedBrand",
                    "specifications": {"ram": "32GB", "storage": "1TB SSD"},
                    "features": ["per-key RGB"],
                    "low_stock_threshold": 2,
                },
            )
            registered = client.post(
                "/auth/register",
                json={"email": "customer@example.com", "password": "correct-horse-battery"},
            )
            logged_in = client.post(
                "/auth/login",
                json={"email": "customer@example.com", "password": "correct-horse-battery"},
            )
            rejected_login = client.post(
                "/auth/login",
                json={"email": "customer@example.com", "password": "wrong-password"},
            )
            admin_token_response = client.post(
                "/auth/admin/token",
                headers={"X-Admin-Key": "test-admin-key"},
            )
            admin_token_headers = {
                "Authorization": f"Bearer {admin_token_response.json()['access_token']}"
            }
            admin_token_products = client.get("/orders", headers=admin_token_headers)
            password_admin_login = client.post(
                "/auth/admin/login",
                json={"password": "test-admin-password-2026"},
            )
            wrong_admin_password = client.post(
                "/auth/admin/login",
                json={"password": "wrong-admin-password"},
            )
            password_admin_orders = client.get(
                "/orders",
                headers={"Authorization": f"Bearer {password_admin_login.json()['access_token']}"},
            )
            auth_headers = {
                "Authorization": f"Bearer {logged_in.json()['access_token']}"
            }
            account_info = client.get("/auth/me", headers=auth_headers)
            authenticated_conversation = client.post(
                "/conversations",
                headers=auth_headers,
            )
            authenticated_conversation_read = client.get(
                f"/conversations/{authenticated_conversation.json()['id']}",
                headers=auth_headers,
            )
            foreign_conversation_read = client.get(
                f"/conversations/{authenticated_conversation.json()['id']}"
            )
            authenticated_conversation_chat = client.post(
                "/chat",
                headers=auth_headers,
                json={
                    "conversation_id": authenticated_conversation.json()["id"],
                    "message": "show phones",
                },
            )
            foreign_conversation_chat = client.post(
                "/chat",
                json={
                    "conversation_id": authenticated_conversation.json()["id"],
                    "message": "show phones",
                },
            )
            cart_added = client.post(
                "/cart/items",
                headers=auth_headers,
                json={"product_id": 9, "quantity": 1},
            )
            cart_read = client.get("/cart", headers=auth_headers)
            checkout_preview = client.post(
                "/checkout/prepare",
                headers=auth_headers,
                json={
                    "customer_name": "Test Customer",
                    "customer_email": "customer@example.com",
                    "customer_address": "Test Street, Ahmedabad",
                },
            )
            checkout_confirmed = client.post(
                "/checkout/confirm",
                headers=auth_headers,
                json={
                    "customer_name": "Test Customer",
                    "customer_email": "customer@example.com",
                    "customer_address": "Test Street, Ahmedabad",
                    "idempotency_key": "checkout-test-001",
                },
            )
            duplicate_checkout = client.post(
                "/checkout/confirm",
                headers=auth_headers,
                json={
                    "customer_name": "Test Customer",
                    "customer_email": "customer@example.com",
                    "customer_address": "Test Street, Ahmedabad",
                    "idempotency_key": "checkout-test-001",
                },
            )
            my_orders = client.get("/orders/me", headers=auth_headers)
            my_order = client.get(
                f"/orders/me/{checkout_confirmed.json()['id']}",
                headers=auth_headers,
            )
            second_registered = client.post(
                "/auth/register",
                json={"email": "other-customer@example.com", "password": "another-correct-password"},
            )
            second_login = client.post(
                "/auth/login",
                json={"email": "other-customer@example.com", "password": "another-correct-password"},
            )
            other_headers = {
                "Authorization": f"Bearer {second_login.json()['access_token']}"
            }
            other_orders = client.get("/orders/me", headers=other_headers)
            other_order = client.get(
                f"/orders/me/{checkout_confirmed.json()['id']}",
                headers=other_headers,
            )
            invalid_token_orders = client.get(
                "/orders/me",
                headers={"Authorization": "Bearer invalid.token"},
            )
            completed_order = client.patch(
                f"/orders/{checkout_confirmed.json()['id']}/status",
                headers={"X-Admin-Key": "test-admin-key"},
                json={"status": "completed"},
            )
            pending_order = client.patch(
                f"/orders/{checkout_confirmed.json()['id']}/status",
                headers={"X-Admin-Key": "test-admin-key"},
                json={"status": "pending"},
            )
            stock_before_order_delete = client.get("/products/9").json()["stock"]
            deleted_order = client.delete(
                f"/orders/{checkout_confirmed.json()['id']}",
                headers={"X-Admin-Key": "test-admin-key"},
            )
            stock_after_order_delete = client.get("/products/9").json()["stock"]
            notification_events_after = client.get(
                "/notifications/events",
                headers={"X-Admin-Key": "test-admin-key"},
            )
            notification_preview = client.post(
                "/notifications/preview?limit=10",
                headers={"X-Admin-Key": "test-admin-key"},
            )
            final_audit_events = client.get(
                "/audit/events",
                headers={"X-Admin-Key": "test-admin-key"},
            )
            previous_limit = settings.rate_limit_per_minute
            main_module._rate_limit_buckets.clear()
            settings.rate_limit_per_minute = 1
            limited_first = client.post("/chat", json={"message": "show phones"})
            limited_second = client.post("/chat", json={"message": "show phones"})
            settings.rate_limit_per_minute = previous_limit
            main_module._rate_limit_buckets.clear()

            assert health.status_code == 200
            assert ready.status_code == 200
            assert ready.json()["status"] == "ready"
            assert ready.json()["database"] == "ok"
            assert ready.headers.get("x-request-id") == "smoke-ready-001"
            assert cors_health.headers.get("access-control-allow-origin") == "http://localhost:5174"
            assert "access-control-allow-origin" not in cors_blocked.headers
            assert health.headers.get("x-content-type-options") == "nosniff"
            assert health.headers.get("x-frame-options") == "DENY"
            assert products.status_code == 200
            assert len(products.json()) == 82
            assert paged_products.status_code == 200
            assert len(paged_products.json()) == 3
            assert paged_products.json()[0]["id"] == 3
            assert chat.status_code == 200
            assert conversation.status_code == 201
            assert first_turn.status_code == 200
            assert follow_up.status_code == 200
            assert follow_up.json()["conversation_id"] == conversation.json()["id"]
            assert "cheaper option" in follow_up.json()["answer"].lower()
            assert "₹21,999" in follow_up.json()["answer"]
            assert conversation_read.status_code == 200
            assert len(conversation_read.json()["messages"]) == 4
            assert authenticated_conversation.status_code == 201
            assert authenticated_conversation_read.status_code == 200
            assert authenticated_conversation_chat.status_code == 200
            assert foreign_conversation_read.status_code == 404
            assert foreign_conversation_chat.status_code == 404
            assert detail_chat.status_code == 200
            assert "Nova X1 Pro" in detail_chat.json()["answer"]
            assert recommendation_chat.status_code == 200
            assert "ranked" in recommendation_chat.json()["answer"].lower()
            assert comparison.status_code == 200
            assert len(comparison.json()["products"]) == 2
            assert "missing_data_note" in comparison.json()
            assert document.status_code == 201
            assert document.json()["chunk_count"] >= 1
            assert uploaded_docx.status_code == 201
            assert uploaded_docx.json()["title"] == "nova-guide.docx"
            assert uploaded_pdf.status_code == 201
            assert uploaded_pdf.json()["title"] == "warranty.pdf"
            assert retrieval.status_code == 200 and retrieval.json()["results"]
            assert retrieval.json()["results"][0]["local_vector_score"] >= 0
            assert "lexical_overlap" in retrieval.json()["results"][0]
            assert rag_chat.status_code == 200
            assert "Sources:" in rag_chat.json()["answer"]
            assert low_stock_job.status_code == 200
            assert low_stock_job.json()["job_type"] == "low_stock_monitor"
            assert low_stock_job.json()["status"] == "completed"
            assert low_stock_job.json()["attempts"] == 1
            assert jobs.status_code == 200 and len(jobs.json()) >= 1
            assert scheduler_status.status_code == 200
            assert scheduler_status.json()["mode"] == "on_demand_only"
            assert audit_events.status_code == 200
            assert notification_events.status_code == 200
            assert any(event["event_type"] == "automation.low_stock.completed" for event in notification_events.json())
            assert any(event["action"] == "automation_completed" for event in audit_events.json())
            assert analytics.status_code == 200 and analytics.json()["products"]["count"] == 82
            assert created.status_code == 201
            assert created.json()["specifications"]["ram"] == "16GB"
            assert created.json()["metadata"]["source"] == "test"
            assert unauthorized_create.status_code == 401
            assert updated.status_code == 200
            assert updated.json()["brand"] == "UpdatedBrand"
            assert updated.json()["specifications"]["ram"] == "32GB"
            assert updated.json()["low_stock_threshold"] == 2
            audit_events_after = client.get("/audit/events", headers={"X-Admin-Key": "test-admin-key"})
            assert any(event["action"] == "product_create" for event in audit_events_after.json())
            assert registered.status_code == 201
            assert logged_in.status_code == 200
            assert logged_in.json()["token_type"] == "bearer"
            assert account_info.status_code == 200
            assert account_info.json()["email"] == "customer@example.com"
            assert account_info.json()["is_active"] is True
            assert rejected_login.status_code == 401
            assert admin_token_response.status_code == 200
            assert admin_token_response.json()["role"] == "admin"
            assert admin_token_products.status_code == 200
            assert password_admin_login.status_code == 200
            assert password_admin_login.json()["role"] == "admin"
            assert wrong_admin_password.status_code == 401
            assert password_admin_orders.status_code == 200
            assert cart_added.status_code == 200
            assert cart_read.status_code == 200 and len(cart_read.json()["items"]) == 1
            assert checkout_preview.status_code == 200
            assert checkout_confirmed.status_code == 201
            assert duplicate_checkout.status_code == 201
            assert duplicate_checkout.json()["id"] == checkout_confirmed.json()["id"]
            assert my_orders.status_code == 200 and len(my_orders.json()) == 1
            assert my_order.status_code == 200
            assert my_order.json()["id"] == checkout_confirmed.json()["id"]
            assert second_registered.status_code == 201
            assert second_login.status_code == 200
            assert other_orders.status_code == 200 and other_orders.json() == []
            assert other_order.status_code == 404
            assert invalid_token_orders.status_code == 401
            assert completed_order.status_code == 200 and completed_order.json()["status"] == "completed"
            assert pending_order.status_code == 200 and pending_order.json()["status"] == "pending"
            assert deleted_order.status_code == 200
            assert stock_after_order_delete == stock_before_order_delete + 1
            assert any(event["action"] == "order_status_update" for event in final_audit_events.json())
            assert any(event["action"] == "order_delete" for event in final_audit_events.json())
            assert notification_events_after.status_code == 200
            assert any(event["event_type"] == "order.created" for event in notification_events_after.json())
            assert any(event["event_type"] == "order.status_changed" for event in notification_events_after.json())
            assert any(event["event_type"] == "order.deleted" for event in notification_events_after.json())
            assert notification_preview.status_code == 200
            assert notification_preview.json()
            assert all(event["status"] == "previewed" for event in notification_preview.json())
            assert limited_first.status_code == 200
            assert limited_second.status_code == 429

            print("HEALTH", health.status_code)
            print("PRODUCTS", products.status_code, len(products.json()))
            print("CHAT", chat.status_code, len(chat.json()["products"]))
            print("DETAIL", detail_chat.status_code, len(detail_chat.json()["products"]))
            print("RECOMMENDATION", recommendation_chat.status_code, len(recommendation_chat.json()["products"]))
            print("COMPARISON", comparison.status_code, len(comparison.json()["products"]))
            print("RAG", document.status_code, retrieval.status_code, rag_chat.status_code)
            print("AUTOMATION_ANALYTICS", low_stock_job.status_code, jobs.status_code, analytics.status_code)
            print("CREATE", created.status_code, created.json()["brand"])
            print("AUTH", registered.status_code, logged_in.status_code, rejected_login.status_code)
            print("CART_CHECKOUT", cart_added.status_code, checkout_preview.status_code, checkout_confirmed.status_code, duplicate_checkout.status_code)

        engine.dispose()


if __name__ == "__main__":
    main()
