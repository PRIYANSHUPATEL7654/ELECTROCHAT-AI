# Implementation Progress

## Status

### 3D storefront and expanded catalog (local)

The local demo now has 82 products across 15 categories. The 32 additional items
include structured specs. All 82 seeded products have illustrative previews,
with category-based geometry and model variations. Search, category filters,
price sorting, local favorites, comparison, the assistant, and sign-in before
demo checkout are connected. The transactional forms and admin workspace remain
standard controls. See the implementation log for the test matrix and remaining
release checks. No production release is included in this milestone.

| Milestone | Status | Evidence |
|---|---|---|
| Foundation and audit | Complete | Documentation, additive product schema, compatibility migration, and passing isolated API smoke test |
| Product intelligence | In progress | Structured fields, comparison API, and interactive comparison tray/modal added; admin editor/detail UI remains |
| Identity and safety | In progress | Customer registration/login, scrypt password hashing, signed expiring tokens, ownership-scoped orders/conversations, rate limits, audit events, and admin role tokens added; dedicated admin user lifecycle remains |
| Assistant and recommendations | In progress | Grounded detail-answer, explainable recommendations, and persistent conversation memory added; Gemini evaluation remains |
| Commerce workflows | In progress | Authenticated carts, checkout preview/confirmation, stock checks, and idempotency added |
| RAG | In progress | Local document ingestion, chunking, keyword retrieval, source metadata, and grounded chat path added; PDF upload/embeddings remain |
| Automation | In progress | Persistent jobs, low-stock workflow, analytics, opt-in scheduler, bounded retries/backoff, and audit events added; outbox/notifications remain |
| UI/UX expansion | In progress | Storefront comparison, admin structured-product/knowledge/audit workspaces, and customer account UI verified; broader responsive/accessibility coverage remains |
| Quality and delivery | In progress | API/AI/security/retry/performance smoke checks, Python compilation, frontend production build, diff checks, and browser regression checks pass; full E2E/load/security matrix remains |

## Foundation milestone evidence

- Python compilation: passed.
- Structured Pydantic product validation: passed.
- Isolated API smoke test: passed.
- Health endpoint: HTTP 200.
- Seeded catalog in isolated test database: 50 products.
- Chat fallback smoke request: HTTP 200, six matched products.
- Structured product creation: HTTP 201 with JSON specifications and metadata preserved.
- No external Gemini request was required for this milestone.
- Customer registration/login smoke checks: passed.
- Detail-question and recommendation smoke checks: passed against the isolated catalog.
- Cart and checkout smoke checks: passed, including duplicate-confirmation idempotency.
- Comparison API smoke check: passed with two products and explicit missing-data note.
- Frontend production build: passed.
- Browser comparison workflow: passed after restarting the backend to load the new route; two selected products rendered in a side-by-side comparison modal with missing-data disclosure.
- Local RAG smoke checks: passed for admin ingestion, retrieval, and source-cited chat response.
- Automation and analytics smoke checks: passed for low-stock job creation, job history, and 50-product analytics.
- Active isolated backend restarted successfully after the latest code changes; health is `ok` and analytics reports 50 products.
- Conversation memory smoke checks: passed for two turns and persisted message history; storefront now reuses the returned conversation ID.
- Follow-up resolution regression fixed and verified: cheaper-product questions now use product IDs stored on the prior assistant turn.
- Browser conversation regression passed after a clean storefront load: `Show me phones` returned six phone cards, followed by `Which one is cheaper?` returning Orion Note 12 Lite at ₹21,999.
- Added additive compatibility handling for `conversation_messages.product_ids` so older local development databases can start without destructive migration.
- Added stale-conversation recovery in the frontend: a 404 for an old conversation ID automatically starts a fresh conversation.
- Removed an unnecessary database rollback from the Gemini fallback path; failed external-model calls no longer discard newly-created conversation state.
- Latest verification: isolated API smoke test passed; Python compilation and `git diff --check` passed; frontend production build passed; browser flow passed.
- Gemini integration hardening: removed the obsolete `automatic_continuation` argument rejected by the installed `google-genai` SDK; added a no-network contract test and reran the full backend regression successfully.
- Admin product intelligence UI: added editable brand, model, warranty, low-stock threshold, specifications JSON, features, highlights, compatibility, advantages, and limitations fields with safe form serialization.
- Admin browser verification passed: dashboard loaded with API connected, 50 catalog products, and all structured product fields visible.
- Admin API safety regression passed: unauthenticated product creation returns HTTP 401; authenticated structured updates persist brand, specifications, features, and low-stock threshold values.
- RAG file ingestion baseline added: admin-protected base64 upload endpoint supports TXT/MD/CSV/JSON, DOCX XML extraction, and simple text-based PDF extraction; isolated DOCX and PDF tests pass.
- RAG admin experience added: Knowledge base tab supports local file selection, optional product linkage, upload/index action, supported-format guidance, and retrieval behavior explanation; browser rendering passed.
- Automation scheduler foundation added: configurable opt-in local background task, durable low-stock job execution, scheduler status endpoint, and graceful shutdown; default development mode remains on-demand-only.
- Security hardening added: configurable in-memory rate limiting for chat, authentication, and document-ingestion endpoints; explicit behavioral regression confirms HTTP 429 enforcement.
- AI evaluation harness added with six deterministic cases covering search, budget constraints, recommendations, detail groundedness, stock filtering, and conversational follow-up; latest score is 6/6 (100%) on the isolated seeded catalog.
- Durable audit trail added for product mutations, knowledge ingestion, order changes, and automation runs, with an admin audit-events endpoint; regression checks pass.
- Admin audit-trail UI added with recent event counts, actor/action/resource display, timestamps, and JSON details; frontend production build passes. Browser rendering was not re-verified in this pass because the controlled browser was on the ChatGPT tab.
- AI grounding hardening completed: recommendation intent now precedes detail keywords, exact product names receive a strong relevance boost, and named-product availability questions resolve to the requested product. The 100-case evaluation passes 100/100.
- Customer order-history API added: authenticated customers can list and retrieve only their own orders; isolated checkout regression confirms ownership-scoped access.
- Guest orders remain supported while authenticated `/orders` creation now associates the order with the optional customer identity, enabling future storefront account history without breaking existing checkout.
- Customer account UI added to the storefront: optional sign-in/register modal, owned-order history, sign-out, and bearer propagation on checkout. Guest checkout remains available. Local browser verification confirmed the sign-in modal and controls render.
- Full regression after account UI: `backend/tests/test_api_smoke.py` passed; `test_gemini_contract.py` passed; six-case evaluation passed 6/6 (100%); 100-case deterministic evaluation passed 100/100 (100%); frontend production build passed; Python compilation and `git diff --check` passed.
- Customer ownership regression expanded: a second customer receives an empty order list, cannot retrieve the first customer's order, and malformed bearer tokens are rejected with HTTP 401.
- Account-session resilience improved: the storefront clears an expired customer token and returns the user to a sign-in state instead of retaining a dead session.
- Latest complete verification: API smoke passed; Gemini contract passed; AI evaluations passed 6/6 and 100/100; frontend build passed; Python compilation passed; `git diff --check` passed.
- HTTP hardening added: configurable allowlisted CORS origins replaced wildcard CORS, and API responses now include `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and restrictive `Permissions-Policy` headers.
- CORS/security regression passed: the configured local storefront origin is allowed, an unapproved origin is not granted CORS access, and security headers are present. Compose and Render configuration now expose CORS as an explicit environment setting.
- Hardening verification: API smoke, Gemini contract, 100-case evaluation, frontend production build, Python compilation, and diff checks all passed.
- Order-management regression expanded: admin status transitions pending→completed→pending are verified, pending-order deletion restores inventory, and both status/delete operations create audit events.
- Commerce/admin verification remains green after the order workflow checks: API smoke, Gemini contract, six-case evaluation, 100-case evaluation, frontend build, compilation, and diff checks passed.
- Admin order actions now disable while saving and show progress text, preventing duplicate status/delete submissions from double-click races. Frontend build and isolated API regression remain green.
- Observability hardening added: `/ready` performs a real database connectivity check and returns HTTP 503 when unavailable; every response receives a validated `X-Request-ID` correlation header.
- Readiness/correlation regression passed in the isolated API suite.
- Conversation ownership hardening added: authenticated conversations are linked to their customer, protected reads/chat turns return 404 to unauthenticated or foreign users, and guest conversations remain supported.
- Legacy compatibility preserved with an additive `conversations.user_id` schema upgrade; the storefront now forwards the optional customer bearer token on chat requests.
- Conversation security regression passed alongside the full API, AI, build, compile, and diff verification block.
- Accessibility baseline added to the storefront: skip-to-chat navigation, labeled chat input, polite chat live region, semantic modal roles, modal titles, and labeled account/order fields.
- Accessibility changes passed the frontend production build and did not affect the isolated API regression.
- Client resilience added: API requests now have a configurable 30-second default timeout for Render cold starts with a clear timeout error, and a React error boundary provides a recoverable refresh screen for unexpected render failures.
- Desktop viewport layout refined: the storefront, hero, catalog and assistant now fit inside one viewport; only the catalog and chat content scroll internally.
- Resilience verification passed: frontend production build, API smoke, Python compilation, and diff checks all passed.
- Automation reliability added: low-stock monitoring now uses configurable bounded retries and backoff, records actual attempt counts, and preserves a durable failed job when all attempts are exhausted.
- Automation retry tests passed for both recovery after transient failures and terminal failure after the configured attempt limit.
- Admin security cleanup completed: removed hardcoded username/password guidance from the frontend login, retained environment-provided API-key entry, and switched backend key comparison to constant-time validation.
- Local performance smoke measured 30 deterministic chat requests: p50 **10.83 ms**, p95 **15.68 ms**, maximum **20.92 ms** on the isolated development environment. This is a baseline, not a production capacity claim.
- Secret-safety documentation cleanup completed: removed hardcoded demo credentials and default-looking admin key instructions from README/DETAILED_STEPS; MCP admin operations now require `STORE_ADMIN_API_KEY` to be explicitly set.
- Repeat performance smoke after the final block: 30 requests, p50 **10.33 ms**, p95 **12.49 ms**, maximum **19.76 ms**; this remains a local deterministic baseline.
- Payment safety decision implemented: checkout now opens a clearly labeled non-functional gateway preview and explicitly warns visitors not to enter financial information. No gateway SDK, payment API, card field, or real transaction path was added.
- The existing order endpoint is reached only after the user chooses `Create demo order — no payment`; the completion screen repeats that no money was collected.
- Production configuration guard added: when `ENVIRONMENT=production`, startup rejects SQLite, placeholder admin/auth secrets, wildcard CORS, or disabled rate limiting before creating tables or serving traffic.
- Configuration guard regression passed for both unsafe and safe production configurations; local development behavior remains unchanged.
- RAG retrieval improved with deterministic local hashed-vector similarity blended with lexical overlap. Retrieval responses now expose both component scores for observability; no external embedding service was introduced.
- RAG regression passed with source retrieval, vector-score metadata, full AI evaluation, performance smoke, frontend build, compilation, and diff checks.
- Admin role-token path added: the configured API key can be exchanged for a short-lived signed `admin` bearer token, and protected admin routes accept either the constant-time API key or the role token. Existing local API-key compatibility remains intact.
- Admin role-token regression passed through token issuance and protected order access.
- Durable outbox foundation added for future notifications: order creation/status/deletion and low-stock automation now enqueue local pending events, with an admin read-only event ledger endpoint. No email/SMS/webhook delivery is performed.
- Outbox regression passed for order and automation event types; full API, AI, frontend build, compile, and diff checks remained green.
- Bounded pagination added to product, admin order, customer order, automation job, audit, and outbox listing endpoints with safe defaults and maximum page sizes.
- Pagination regression passed for catalog offsets; full API, AI, frontend build, compilation, and diff checks remained green.
- Local notification lifecycle preview added: `/notifications/preview` claims bounded pending outbox events and marks them `previewed` without sending any external message.
- Preview-worker regression passed with event status and attempt updates; full API, security, AI, frontend build, compile, and diff checks remained green.
- Concurrent request smoke passed with 16 requests across 8 workers against one application lifespan; health, paginated catalog, and chat all returned HTTP 200.
- Initial concurrency harness failure was retained and corrected: simultaneous TestClient startup caused SQLite DDL contention, so the harness now isolates startup from request concurrency.
- Release checklist added with verified local gates, production prerequisites, and explicitly disabled payment/notification behaviors. Placeholder admin-key examples were removed from Docker, Postman, MCP, and setup documentation.
- Frontend demo-payment contract test added; it requires the visible no-payment warning and rejects gateway/card-field markers.
- Demo-payment contract now passes after correcting an intentional-warning false positive; frontend safety/build, auth, concurrency, compile, and diff checks are green.
- Accessibility contract test added and passing for the implemented keyboard/screen-reader baseline; a full WCAG/screen-reader audit remains explicitly separate.
- Authentication security suite added: password hashes, wrong-password rejection, token tampering, expiration, customer-role claims, and admin-role claims are directly tested.
- Security suite and full regression passed without network calls or exposed credentials.
- Technical handbook and demo runbook added, documenting architecture, trust boundaries, safety decisions, verification evidence, and remaining production work.
- Final block checks: frontend build, API smoke, performance smoke, Python compilation, diff checks, and repository secret-pattern scan completed without exposed live credentials.
