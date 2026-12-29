# Implementation Log

## 2026-12-24 — Foundation started

- Confirmed branch `feature/electrochat-ai-automation`.
- Preserved pre-existing uncommitted work.
- Confirmed the external checkpoint and local database backup.
- Added repository guidance, audit, architecture, requirements, plan, progress, decision, and limitation tracking documents.
- Added additive product knowledge fields for brand/model/specifications/features/highlights/compatibility/warranty/advantages/limitations/metadata/availability/low-stock threshold.
- Added compatibility schema updates for existing databases without dropping columns or rows.
- Added `backend/tests/test_api_smoke.py` with an isolated SQLite API smoke test.
- Fixed a response-schema collision where SQLAlchemy `MetaData` shadowed the product metadata JSON field.
- Verified: Python compilation, Pydantic validation, and API smoke test passed.
- Started identity foundation with customer registration/login, standard-library scrypt password hashing, and HMAC-signed expiring bearer tokens.
- Extended the deterministic assistant fallback with grounded product-detail answers and explainable recommendation ranking under hard budget/category/stock constraints.
- Added authenticated persistent carts, checkout preparation, explicit confirmation, stock validation, customer ownership, and idempotency-key duplicate protection.
- Added a comparison API that normalizes catalog specification keys and explicitly marks unavailable values instead of inferring them.
- Added storefront comparison tray, product-card selection, comparison modal, stock/price summary, and catalog-missing-data disclosure.
- Browser verification initially observed HTTP 405 from a stale backend process; restarting the isolated server loaded the route and the comparison workflow passed.
- Added a zero-cost local knowledge base with bounded text ingestion, overlapping chunks, metadata-filtered token retrieval, source references, and document-grounded chat responses.
- Added persistent automation job records, a low-stock monitoring workflow, job history API, and real admin analytics overview.
- Restarted the isolated backend after RAG/automation changes and verified health plus 50-product analytics through the running API.
- Added persistent conversations/messages and wired the storefront chat client to reuse conversation IDs for follow-up context.
- Fixed a conversation-memory quality defect by persisting assistant product IDs and resolving cheaper/more-expensive follow-ups against the prior result set.
- Browser regression exposed an older local schema missing `conversation_messages.product_ids`; added a non-destructive compatibility column upgrade and restarted only the isolated backend.
- Browser regression then exposed stale conversation IDs after runtime/database replacement; frontend now retries a 404 conversation with a new conversation automatically.
- Browser regression exposed an unnecessary `db.rollback()` in the Gemini failure fallback, which could discard conversation state; removed the rollback because the Gemini request does not write through the application database session.
- Final local verification for this milestone: API smoke passed, frontend build passed, Python compile and diff checks passed, and browser chat plus cheaper follow-up passed.
- Inspected the installed `google-genai` interaction signature and found `automatic_continuation` was no longer accepted. Removed it from initial and follow-up interaction calls, added `backend/tests/test_gemini_contract.py`, and verified the contract without making a network request.
- Extended the admin product form to edit structured product intelligence. Line-based fields serialize to arrays, specifications use validated JSON, and existing records convert back into editable form values.
- Browser admin verification passed with API connected, 50 catalog records, and all structured fields rendered.
- Extended the isolated API regression to cover admin authorization rejection and structured product updates. Both passed without touching the production database.
- Added zero-cost document extraction helpers and `/knowledge/files`. DOCX files are read from their XML package; simple text PDF operators are extracted without third-party dependencies; unsupported formats and unreadable documents return validation errors.
- Added isolated regression fixtures for DOCX and PDF upload/ingestion. Both return HTTP 201 and create indexed chunks.
- Added the admin Knowledge base workspace with local file selection, optional catalog product linkage, base64 upload, chunk-count feedback, and explicit scanned-PDF limitation guidance.
- Browser verification passed: the new tab rendered with API connected and all upload controls visible.
- Added `backend/app/automation.py` with reusable low-stock job execution and an opt-in asyncio scheduler. Added `automation_enabled` and interval settings, scheduler status reporting, durable failed-job records, and graceful lifespan shutdown.
- Verified the scheduler foundation through the isolated API regression; the running development server uses the safe disabled-by-default setting.
- Added a configurable single-instance in-memory rate limiter for chat, auth, and knowledge ingestion. Added a behavioral test proving the second request over a one-per-minute test limit returns HTTP 429 with retry guidance.
- Added `backend/tests/test_ai_evaluation.py` with a repeatable six-case deterministic evaluation score. The first evaluator expectation incorrectly required missing specifications; corrected it to accept the assistant's explicit missing-data disclosure, and the final score passed 6/6.
- Added `AuditEvent` persistence, reusable audit recording, and `/audit/events`. Product create/update/delete, knowledge ingestion, order changes, and automation runs now leave durable administrative/system events.
- Added regression assertions for audit events. Initial assertion ordering was corrected so product creation is checked after the mutation; final smoke, evaluation, Gemini contract, compilation, and diff checks pass.
- Added an Admin Audit trail tab that consumes `/audit/events` and renders recent operational history. Build verification passed; browser verification was intentionally not claimed after the controlled browser session was found on an unrelated tab.
- Expanded evaluation to exactly 100 deterministic customer questions. Three real assistant defects were found and fixed: recommendation phrases were shadowed by camera/detail terms, exact product names were not prioritized in detail retrieval, and named availability questions were treated as broad stock searches.
- Final full AI regression: API smoke passed, Gemini contract passed, 6-case evaluation passed 6/6, 100-case evaluation passed 100/100, Python compilation passed, and diff checks passed.
- Added `/orders/me` and `/orders/me/{order_id}` with authenticated ownership filtering. Checkout regression confirms the created customer can retrieve its own order.
- Added optional bearer identity to the public order-creation route: guest checkout remains valid, while authenticated checkout stores `user_id` for ownership-scoped history.
- No production database or deployment target was accessed.
- Added configurable CORS allowlisting with safe local defaults. The API no longer uses wildcard origins; deployment configuration exposes `CORS_ALLOWED_ORIGINS` for an explicit frontend origin.
- Added lightweight security response headers for content sniffing, framing, referrer policy, and browser permissions. The isolated smoke suite verifies allowed and unapproved origins plus the response headers.
- Re-ran the complete hardening regression successfully without accessing production infrastructure.
- Expanded isolated order regression to verify admin status transitions, pending-order inventory restoration on deletion, and audit events for both operations.
- The order queue backend behavior is now covered for the key fulfillment lifecycle, including stock-safety behavior on destructive admin actions.
- Added an in-flight order-action guard to the admin UI. Status changes and deletions cannot be submitted twice for the same order while the first request is pending.
- Added a database-backed `/ready` endpoint for deployment health checks and a validated request-correlation header middleware. The smoke suite verifies both behaviors.
- Bound authenticated conversations to customer accounts and enforced ownership on conversation reads and follow-up chat turns. Anonymous conversations remain backward-compatible, while the storefront forwards customer tokens when available.
- Added a non-destructive compatibility column upgrade for older local `conversations` tables and regression assertions for authorized versus foreign access.
- Added a low-cost accessibility baseline to the storefront and modal workflows: keyboard skip navigation, screen-reader labels, live chat updates, and dialog semantics.
- Rebuilt the frontend and reran the API smoke suite after the accessibility changes; both passed.
- Added a configurable frontend request timeout (`VITE_API_TIMEOUT_MS`, default 15 seconds) and a top-level React error boundary with a refresh recovery action.
- Increased the configurable frontend request timeout default to 30 seconds because the free Render service may need more than 15 seconds to wake from a cold start; `VITE_API_TIMEOUT_MS` still overrides it.
- Reworked the desktop storefront into a fixed viewport frame: the page no longer scrolls vertically at desktop widths, while the catalog and chat history retain independent internal scrolling. The large hero layout remains visible within the browser height.
- Added configurable automation retry policy (`AUTOMATION_MAX_ATTEMPTS`, default 3; zero-cost backoff configurable) to the low-stock monitor. Successful jobs record actual attempts, while exhausted failures remain durable and auditable.
- Added `backend/tests/test_automation_retries.py` with transient-recovery and terminal-failure scenarios; both passed with the full API/AI/frontend regression.
- Removed misleading hardcoded admin username/password guidance from the admin UI and changed API-key validation to constant-time comparison. Admin identity remains an explicit future limitation rather than being overstated as complete.
- Added `backend/tests/test_performance_smoke.py`. Thirty isolated chat requests measured p50 10.83 ms, p95 15.68 ms, and max 20.92 ms; results are recorded as a local fallback-model baseline.
- Repository safety scan found documentation-only example credentials. Replaced them with explicit private-key placeholders and removed hardcoded admin credential guidance from the README and setup steps.
- Repeat performance run measured p50 10.33 ms, p95 12.49 ms, and max 19.76 ms over 30 isolated requests; the earlier baseline remains recorded for comparison.
- Implemented the approved payment safety approach: a local gateway-preview screen clearly states that no payment processing is connected and instructs visitors not to enter financial data. No external gateway or payment collection was introduced.
- The browser verification attempt could not reach the local dev ports from the controlled browser (`ERR_CONNECTION_TIMED_OUT`), so no browser success claim is made for this payment UI; frontend build and API regression passed.
- Added `validate_runtime_config()` and a startup guard for production mode. It fails fast on ephemeral SQLite, placeholder secrets, wildcard CORS, or disabled rate limiting while preserving the local development defaults.
- Added `backend/tests/test_config_validation.py`; unsafe production settings are rejected and a valid PostgreSQL-style configuration is accepted without opening a database connection.
- Added a deterministic hashed-vector ranking aid to local RAG retrieval using token and character-trigram features. It is explicitly treated as a ranking heuristic, not a semantic embedding model, and remains zero-cost/offline.
- Retrieval responses now include `lexical_overlap` and `local_vector_score` diagnostics; isolated RAG and full regression checks passed.
- Added `/auth/admin/token`: a valid configured admin API key can issue a short-lived signed role token. Protected admin routes accept the token or the existing API key, so existing local workflows are not broken.
- Added regression coverage for admin token issuance and protected-route access; full API, AI, build, compile, and diff checks passed.
- Added `OutboxEvent` persistence and `/notifications/events` admin visibility. Commerce and automation mutations enqueue durable local events for a future delivery worker without contacting external notification providers.
- Smoke coverage verifies `order.created`, `order.status_changed`, `order.deleted`, and `automation.low_stock.completed` events.
- Added `limit`/`offset` pagination to product, order, automation, audit, notification, and customer-order list APIs. Existing default response behavior remains compatible while preventing unbounded list queries.
- Added isolated catalog pagination assertions and reran the full regression successfully.
- Added `preview_pending_events()` and protected `/notifications/preview`. It provides a local no-send processing lifecycle, updates attempts and processed timestamps, and never contacts an external provider.
- Smoke coverage verifies pending events are claimed and returned as `previewed`.
- Added `backend/tests/test_concurrency_smoke.py`. The first version exposed concurrent lifespan/table-creation contention in the test harness; it was corrected to use one lifespan and concurrent requests, which then passed 16 requests across 8 workers.
- Added `docs/RELEASE_CHECKLIST.md` and audited setup examples to remove default-looking admin keys. Docker Compose now requires `ADMIN_API_KEY` to be explicitly supplied.
- Added `frontend/tests/test_demo_payment_contract.mjs` and `npm run test:safety` to prevent accidental introduction of real payment SDKs or financial input fields.
- The first safety-contract run correctly found a test false positive because the legitimate warning text contains the words `card numbers` and `CVV`; the forbidden-marker list was narrowed to SDK and field identifiers, and the corrected test passed.
- Added `npm run test:accessibility` to guard the implemented skip link, labeled chat input, live region, and modal semantics.
- Added `backend/tests/test_auth_security.py` covering scrypt verification, tamper rejection, expiration, customer tokens, and admin role tokens.
- The complete security and functional regression passed after the new tests.
- Added `docs/TECHNICAL_HANDBOOK.md` and `docs/DEMO_RUNBOOK.md` from the actual implementation state. They explicitly distinguish working local capabilities from unimplemented production integrations.
- MCP admin calls now fail closed when `STORE_ADMIN_API_KEY` is absent. Final API smoke, performance smoke, frontend build, compile, and diff checks passed.
- Rebuilt the client and reran the isolated backend regression successfully after the resilience changes.
- Added the customer-facing account experience: sign-in/register modal, token persistence in local storage, owned-order listing, sign-out, and authenticated checkout linkage. The account remains optional so guest purchases continue to work.
- Browser verification confirmed the storefront renders the `Sign in` control and opens the customer-account dialog with email/password fields and the registration toggle. No production service or database was used.
- Post-account verification: frontend build passed; API smoke passed; Gemini contract passed; deterministic evaluations passed 6/6 and 100/100; Python compile and diff checks passed.
- Added negative ownership/security assertions to the isolated smoke suite: another customer cannot see or retrieve the first customer's order, and invalid bearer tokens are denied.
- Fixed stale-session behavior in the storefront account panel. A 401 while loading order history removes the stored token and returns the panel to sign-in mode.
- Re-ran the full verification block after the fix: all API, AI, build, compile, and diff checks passed.
- Started the backend and frontend on isolated temporary ports with an isolated SQLite database; both reported successful startup. The restricted in-app browser could not reach localhost because it runs in a separate network sandbox, so no browser success was claimed for the newest demo-payment UI. Services were stopped after verification.
- Rebranded public-facing project copy from the legacy storefront name to ElectroChat AI across the storefront, page title, assistant messages, API title, MCP display name, Postman collection metadata, package metadata, README, and guides. Frontend production build, payment-safety contract, accessibility contract, backend Python compilation, and diff checks passed.
# 2026-12-24 - Chat routing and scroll regression fix

- Reported regression: scrolling the storefront could jump the document back toward the assistant, and a new category request such as `show me phones` could inherit an earlier `laptop` category from conversation history.
- Root causes: the frontend auto-scroll effect depended on the rotating activity-message index and called `scrollIntoView`, which can scroll the page itself; the backend passed the full conversation transcript into deterministic category detection, allowing an older category to win.
- Fix: the chat list now owns scrolling through a `scrollTo` call on its own overflow container and the effect runs only when messages change. The current user request is now used for catalog intent/fallback routing while conversation context remains available to Gemini.
- Regression coverage: added a laptop-to-phones conversation switch case to `backend/tests/test_ai_evaluation.py`; frontend build, accessibility contract, payment-safety contract, and diff checks passed. The isolated Python evaluation runner could not complete in this workspace because its application startup hung, so no result is claimed for that runner.
# 2026-12-24 - Expired customer-session recovery

- Reported regression: chat could show `Invalid or expired token` on the first turn and remain unusable afterward.
- Root cause: the browser persisted `customerToken`, but chat attached it to every request without recovering when the optional-user API rejected an expired token.
- Fix: on a chat 401 with a customer token, the storefront removes only the customer session token, resets the conversation ID, and retries the same request once as a guest. Valid authenticated sessions and order flows remain unchanged.
- Regression coverage: added an invalid-token API contract case; the frontend build and existing safety/accessibility contracts remain required before deployment.
# 2026-12-24 - Multi-intent catalog questions

- Requested capability: answer independent catalog clauses in one message, such as `show highest priced laptops and lowest priced phones`.
- Fix: added conservative multi-intent splitting when each clause has its own recognizable category. Each clause is evaluated independently, then answers and product IDs are combined in order. Constraint conjunctions such as `phones in stock and under 30000` remain a single request.
- Scope: catalog, stock, price, category, recommendation, and product-detail questions remain grounded in the live database; unsupported general-knowledge questions are still answered only when Gemini is configured and otherwise disclose catalog scope.
- Regression coverage: added a deterministic multi-intent evaluation requiring both Laptops and Phones plus independent ascending/descending qualifiers.
# 2026-12-24 - Explicit category precedence over conversational comparisons

- Reported regression: after asking for cheapest products, later requests such as `cheapest phone and costliest laptop` kept returning the earlier earbuds.
- Root cause: the conversation follow-up shortcut ran whenever it saw `cheapest`/`lowest price`, even when the new message explicitly named a category. The all-category request also used a global six-item limit instead of selecting one item per category.
- Fix: explicit category requests now bypass prior-card cheaper/expensive shortcuts. Added one-per-category selection for `all/every/each category` price requests and recognized `costliest`/`highest priced` wording.

# 2026-12-25 - Robust multi-category clause parsing

- Reported failure: a request containing comma-separated clauses and a final conjunction, such as `highest priced phone, lowest priced laptop, mid range watch, best camera and highest capacity power bank`, collapsed to a single accessory result.
- Root cause: the previous splitter only accepted conjunction-separated chunks when every chunk already contained a category; comma-separated categories and the `power bank` phrase were not segmented.
- Fix: split at recognized category anchors using the nearest comma/conjunction, add watch and power-bank category aliases, and resolve grounded mid-range and power-bank-capacity queries before generic text search.
- Verification: isolated catalog evaluation now includes a five-category regression covering highest phone, lowest laptop, mid-range smartwatch, best camera, and highest-capacity power bank.
- Regression coverage: added the exact two-turn cheapest/all-categories then phone/laptop sequence to the deterministic evaluation.
# 2026-12-24 - Explicit-only conversation memory

- Requested behavior: every new question must be independent unless the user explicitly refers to above products or the earlier conversation.
- Fix: conversation history and prior-product comparison shortcuts are now enabled only for explicit references such as `among these`, `above products`, `previous results`, or `from our conversation`. New requests otherwise route from the current message alone.
- Regression coverage: added an independent headphones-to-phones turn and updated the explicit cheaper follow-up to say `among these phones`.

## Expanded catalog and 3D showroom — local milestone

- Added 32 demo items in tablets, monitors, televisions, speakers, projectors,
  routers, controllers and storage. Changes live in backend/app/collection.py,
  seed.py and ai.py. The seed checks collection metadata, adds missing names
  on upgrade and preserves existing IDs and stock. A 50-item upgrade test
  with a stock edit and a repeated seed produced 82 unique items. If every
  second-collection marker is removed, the next startup can seed that group again.
- Reworked frontend/src/main.jsx and index.css. Added Showroom.jsx, Viewer.jsx,
  models.js, store.css and 83 generated WebP previews under public/models.
  Updated Vite and npm configuration. Three.js provides the interactive scene,
  Lucide supplies icons, and DM Sans is bundled locally. Static renders keep
  the grid lightweight and supply the WebGL fallback. These fictional products
  share geometry by type. Individual model renders are illustrative.
- The first dependency fetch failed in the network sandbox and succeeded on
  authorized retry. Switched from a missing latin.css font entry to index.css.
  A first build duplicated public previews through a glob import. A Vite
  filename manifest removed those duplicate assets. The dynamic Three.js
  chunk still triggers Vite's 500 kB advisory (about 137 kB compressed).
- In frontend, npm run render:models generates posters. npm run test:showroom
  runs Playwright Core against local Chrome, FastAPI and temporary SQLite.
  npm run preview:showroom starts a separate isolated preview. The initial
  browser test found ambiguous save buttons when chat and catalog showed the
  same product. Scoping the assertion to the catalog fixed it. Screenshot
  review also prompted separating the rotation control from the model.
- Browser checks passed at 1920×880, 1280×720, 1024×600, 768×960, 390×844 and
  320×568 for page overflow. The flow covered mobile chat, switching featured
  models, keyboard rotation, zoom, saved items, filter/sort, comparison,
  registration, pending order, demo-only preview and order creation, reduced
  motion and unavailable WebGL. The accessibility contract now checks the
  extracted components after its initial single-file assertion failed.
  Frontend build, accessibility markers and payment safety contract passed.
- Backend tests under backend/tests run with python -m tests.test_NAME for
  expanded_catalog, api_smoke, ai_evaluation, ai_evaluation_100, gemini_contract
  and performance_smoke. See experiment 039 for initial failures and fixes.
  Thirty local fallback requests measured 33.79 ms median and 42.98 ms p95.
  No comparable baseline or live model latency measurement was collected.
- Remaining checks include physical mobile GPU performance, a screen-reader
  audit and live provider validation. Publishing and adding products to a
  hosted database require separate user authorization. No new paid services.

# 2026-12-26 - Preserve every category in broad product questions
- Reported failure: a single question requesting a battery-focused phone, budget power bank, TV, speaker, and compatible watch returned only a phone.
- Root causes: `powerbank` without a space was not a category alias; `connect to any phone` was incorrectly treated as another product clause; failed segmentation fell back to the whole message and selected its first category. With Gemini configured, multi-part catalog questions could also be delegated as a single tool-choice interaction and omit categories.
- Fix: recognize concatenated powerbank spelling, ignore a phone mention used only as a compatibility constraint, collapse duplicate clause boundaries, and route detected multi-category catalog queries through deterministic clause-by-clause retrieval before Gemini.
- Additional ranking: product retrieval searches structured specifications, features, compatibility, warranty, advantages, and limitations as well as name/description. Battery-capacity answers use explicit `mAh` facts and disclose missing comparable data. Budget power-bank recommendations require a power-bank match and choose the lowest-priced match. TV/speaker “quality” requests use listed features but disclose when the catalog lacks a comparable quality score.
- Verification: exact user wording passed the isolated API regression and returned Phones, Accessories, Televisions, Speakers, and Smartwatches with PowerBank Slim 10K, Aura Cinema 65, and Tempo Wave included. `test_ai_evaluation.py` passed 12/12; `test_ai_evaluation_100.py` passed 100/100; API smoke, Gemini contract, and expanded catalog tests passed. No external Gemini calls or production database changes were made.

# 2026-12-26 - Password-based admin panel authentication
- Requested change: the admin page should accept a password rather than asking the operator to paste the backend API key.
- Implementation: added password-only `/auth/admin/login`, backed by the server-only `ADMIN_PASSWORD` environment variable. Password verification uses scrypt, login is rate limited to five attempts per minute, and successful sign-in returns a short-lived admin bearer token. The admin UI keeps only that token in session storage and sends it on protected requests. `ADMIN_API_KEY` remains supported for non-browser automation.
- Setup dependency: `ADMIN_PASSWORD` must be set in Render's backend secret environment before the new UI can sign in. It is intentionally not defaulted, stored in source control, or saved in the production database.
- Verification: API smoke proves valid password login, wrong-password rejection, and access to protected orders with the returned token. Frontend build and admin-login accessibility contract pass. Existing API-key admin auth remains covered. No production environment variable or database was changed.
# 2026-12-26 — Customer account overview

- Added an authenticated `/auth/me` endpoint that returns only the current customer's public account fields.
- Expanded the account modal to show account email, membership date, active status, total/in-progress/completed order counts, and each order's date, items, total, status, and delivery address.
- Account details and orders are fetched together using the signed-in customer token. Existing ownership checks on `/orders/me` remain in force.
- Added API, accessibility-contract, and showroom coverage for account and order details.
- Added three-second featured-product rotation. Rotation pauses while the customer hovers or focuses the hero, opens a modal, or switches to chat.
- Verification: isolated backend API smoke passed; frontend production build and accessibility contract passed; browser showroom passed across six viewport sizes, account/order details, and carousel rotation. Build retains the existing advisory that the 3D model chunk is 533.66 kB minified.
# Featured carousel viewer reuse (2026-12-26)

- Removed the featured product key that forced React to unmount and recreate the WebGL viewer for every slide.
- The viewer now retains its renderer and canvas, updating the model in place when the product changes. The product poster remains for initial WebGL startup only, rather than flashing again for each carousel advance.
- Added a browser regression assertion that the same featured canvas element survives a timed product change.
- Verification: `npm run build` passed; `npm run test:showroom` passed, including the new assertion that the same canvas DOM element remains mounted after automatic product rotation. Existing advisory remains that the 3D model chunk is 533.66 kB minified.

# Durable live catalog and order updates (2026-12-27)

- Added a server-sent event stream at `/events`, backed by the existing SQL outbox. Product create/update/delete and order create/status/delete commits publish minimal invalidation signals; order signals also invalidate catalog stock. The endpoint sends no customer or order details and does not consume or alter outbox rows.
- Storefronts refresh products without a page reload. Signed-in account views refresh their own account/order data after order changes. Authenticated admin views refresh products and orders across tabs/sessions and show live/reconnecting/offline state. Manual refresh remains available.
- Reconnects use the SSE event ID cursor and the stream sends a ready signal so clients can resync after initial connection or reconnection. The server checks the shared database outbox about once per second; expected update latency is usually around one second after commit, subject to database, network, and hosting wake-up delays.
- The existing chat request path, intent routing, Gemini integration, prompts, and answer rendering were not changed. Each new chat request continues to read current catalog data through the established API path.
- Verification: isolated SQLite stream integration passed for a committed product edit; the browser showroom opened the storefront, changed stock through the admin API, and observed the updated count without reloading; `test_api_smoke` passed; deterministic assistant evaluation passed 12/12 and 100/100; frontend production build, accessibility contract, payment-safety contract, and six-viewport browser showroom passed. The frontend bundle retains the existing Three.js chunk-size advisory.
- Test history: the first Python command used the wrong venv path; the corrected isolated invocation ran. An initial `TestClient.stream` check blocked because the in-process transport waits for an infinite SSE body; the test was revised to exercise the actual streaming response iterator directly and close it explicitly. The first corrected run then exposed SQLite temp-file cleanup while the generator still held its connection; explicit generator closure and engine disposal fixed it. The final isolated test passed and removed its database cleanly.
- Scope/limits: this provides live invalidation for writes performed through the supported API. Direct SQL edits bypass the outbox and therefore do not push an event. A disconnected browser catches up on stream reconnect; a completely offline browser cannot receive updates until connectivity returns. No paid broker or service was introduced.

