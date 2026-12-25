# Test Report

## Baseline

The initial audit found no automated backend, frontend, security, or end-to-end tests. A first isolated backend smoke test has now been added at `backend/tests/test_api_smoke.py`.

## Planned coverage

- Backend model and schema validation.
- Product search, chat fallback, stock validation, order idempotency, and authorization.
- Frontend API/error states and key interaction flows.
- End-to-end storefront, admin, cart, checkout, RAG, and automation scenarios.

## Foundation milestone execution

- Python compilation: passed.
- Pydantic schema import and structured product validation: passed.
- Isolated FastAPI smoke test: passed. It verified health, 50 seeded products, deterministic chat fallback, and structured product creation.
- Authentication smoke checks: passed for registration, login, bearer token shape, and invalid-password rejection.
- Detail-question and recommendation smoke checks: passed.
- Cart/checkout smoke checks: passed for add, read, prepare, confirm, and duplicate confirmation returning the original order.
- Product comparison smoke check: passed for two products and missing-data disclosure.
- Frontend production build: passed.
- Browser comparison flow: passed after backend restart; two selected products rendered in the comparison modal.
- Local RAG smoke checks: passed for admin document ingestion, retrieval, and source-cited chat response.
- Automation/analytics smoke checks: passed for low-stock workflow persistence, job listing, and catalog analytics.
- Runtime API verification after backend restart: passed; `/health` returned `ok` and admin analytics reported 50 products.
- Clean browser regression: passed; six phone cards rendered and the cheaper follow-up returned Orion Note 12 Lite at ₹21,999 with stock.
- Additive legacy-schema compatibility check: passed after adding the missing conversation product-context column without dropping data.
- Python compilation and `git diff --check`: passed after the latest fixes.
- Gemini SDK contract test: passed without network access; verified the removed unsupported keyword is not sent.
- Admin browser verification: passed; structured product fields rendered and the dashboard loaded 50 products from the isolated API.
- Admin API safety regression: passed; missing admin credentials returned HTTP 401 and authorized structured updates persisted correctly.
- RAG file ingestion regression: passed for synthetic DOCX and text-based PDF uploads; both produced indexed documents and chunks.
- Knowledge-base UI verification: passed; admin tab rendered file selection, product linkage, upload action, and retrieval guidance.
- Automation scheduler regression: passed; on-demand low-stock workflow remains functional and scheduler status reports the safe `on_demand_only` default.
- Rate-limit behavioral regression: passed; the enforced test limit returned HTTP 429 on the second request while normal flows remained successful.
- Deterministic AI evaluation: passed 6/6 (100%) for catalog search, budget constraints, recommendations, detail groundedness, stock filtering, and conversational cheaper-product follow-up.
- Audit-trail regression: passed; automation and product mutation events are queryable through the protected admin endpoint.
- Audit-trail UI build: passed; browser rendering remains pending a clean local storefront tab verification.
- Expanded deterministic AI evaluation: passed 100/100 (100%) after intent and exact-name grounding fixes.
- Customer order-history regression: passed; authenticated order listing and individual retrieval return only the owned checkout order.
- Optional-auth checkout regression: passed; authenticated orders can be linked without breaking guest order creation.
- Conversation memory checks: passed for conversation creation, two-turn chat continuity, history retrieval, and frontend conversation-ID wiring.
- Conversation follow-up regression check: passed; “Which one is cheaper?” returned the lowest-priced product from the previous result set.

## Failure retained for engineering history

The first smoke run failed because the response schema resolved `metadata` to SQLAlchemy's class-level `MetaData` object. The fix was to map the explicit `metadata_json` ORM attribute through a Pydantic pre-validator. The corrected test passes without warnings.

Additional failures retained:

- Browser chat initially returned HTTP 500 because the isolated legacy database lacked `conversation_messages.product_ids`; the compatibility routine now adds that column additively.
- A stale browser conversation ID returned 404 after a runtime replacement; the frontend now retries with a fresh conversation.
- Gemini fallback originally rolled back the newly-created conversation even though Gemini had not written to the database session; removing that rollback preserved structured context and fixed the live follow-up.
