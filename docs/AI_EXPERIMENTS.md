# AI Experiments

Existing behavior includes Gemini function calling for product search, lookup, and comparison plus a deterministic catalog fallback.

## Experiment 001 — Grounded deterministic assistant baseline

- Dataset: isolated seeded catalog with 50 synthetic products.
- Queries: budget catalog search, product-detail question, and laptop recommendation.
- Result: all three API requests returned HTTP 200; the detail response named the requested product; the recommendation response returned ranked product cards and reasons.
- Limitation: this is a functional smoke check, not a statistically meaningful accuracy benchmark. A held-out evaluation set will be added in the evaluation milestone.

## Experiment 002 — Comparison grounding

- Input: two seeded phone products selected from rendered product cards.
- Result: the API returned both products and the UI rendered their prices, availability, headers, and a missing-data warning.
- Failure observed: first browser attempt received `405 Method Not Allowed` because the backend process predated the route.
- Fix: restarted only the isolated development backend; the retry passed.
- Interpretation: this validates integration freshness and grounding behavior, not comparative recommendation accuracy.

## Experiment 003 — Local document retrieval

- Input: synthetic setup-guide text associated with Nova X1 Pro.
- Retrieval: overlapping chunks and token-overlap scoring with product metadata filtering.
- Result: document creation, retrieval, and chat response all passed; the answer included the document title and chunk source.
- Limitation: this is a lexical retrieval baseline, not an embedding or reranking result. Recall and groundedness evaluation remain to be measured on a larger dataset.

## Experiment 004 — Low-stock automation baseline

- Input: isolated seeded catalog and product-specific low-stock thresholds.
- Result: the on-demand workflow persisted a completed job, produced an alert list, and the analytics endpoint reported real catalog counts.
- Limitation: scheduler, retries, notifications, and event delivery are not yet measured.

## Experiment 006 — Runtime recovery and transaction safety

- Failure: a browser follow-up returned `Conversation not found` after a local runtime restart.
- Root cause: the browser held a conversation ID from a prior isolated runtime; the client had no stale-ID recovery path.
- Fix: the frontend retries once without the stale ID when the chat API returns HTTP 404.
- Failure: a live fallback request initially failed to preserve structured product context after Gemini failed.
- Root cause: the fallback called `db.rollback()` even though Gemini had not written to the application session.
- Fix: removed that rollback so conversation creation and assistant result context remain durable.
- Result: browser verification passed with grounded phones and the correct cheaper follow-up; no paid Gemini request was required for the functional result.

## Experiment 007 — Gemini SDK contract hardening

- Failure: the installed `google-genai` SDK rejected `automatic_continuation` before any model request could run.
- Root cause: the application code targeted an older interaction-call signature.
- Fix: removed the unsupported keyword from both initial and tool-result interaction calls; retained `previous_interaction_id` for multi-turn tool execution.
- Verification: no-network contract test passed, deterministic API smoke suite passed, Python compilation passed, and the frontend build passed.
- Cost result: no Gemini request was made during verification.

## Experiment 008 — Zero-cost document file ingestion

- Inputs: synthetic DOCX package containing a setup/warranty paragraph and a text-based PDF containing warranty policy text.
- Result: both files were accepted through the admin-protected upload endpoint, extracted into text, chunked, and persisted with source metadata.
- Decision: use Python standard-library ZIP/XML parsing for DOCX and conservative PDF string extraction to avoid new paid services and heavyweight dependencies.
- Limitation: scanned PDFs, compressed PDF text streams, and complex layout extraction require a later approved parser/OCR milestone.

## Experiment 009 — Opt-in automation scheduler

- Design: reusable low-stock monitor writes one durable `AutomationJob` per execution and runs from an asyncio background loop only when explicitly enabled.
- Safety: the development default is disabled, the monitor reads product inventory and writes only job history, and shutdown signals the loop before application exit.
- Verification: API regression passed with scheduler status `on_demand_only`; the manual low-stock workflow still returned a completed job.
- Remaining: notifications, retry/backoff policy, order-event consumers, and production scheduler deployment remain later milestones.

## Experiment 010 — Local abuse protection baseline

- Scope: chat, registration/login, and document-ingestion endpoints.
- Result: normal API regression remained green; a controlled one-request-per-minute test limit returned HTTP 429 on the next request with `Retry-After` guidance.
- Decision: keep the limiter in memory and configurable for zero-cost single-instance development.
- Limitation: distributed production deployments need a shared store or gateway-level rate limiter before release.

## Experiment 011 — Deterministic evaluation harness

- Dataset: isolated 50-product seeded catalog.
- Cases: phone search, budget laptop filtering, programming recommendation, product detail with missing-data disclosure, in-stock headphone search, and cheaper conversational follow-up.
- Initial failure: the evaluator required a `Specifications:` section even when the catalog had no structured specifications.
- Root cause: the expected behavior was not groundedness-aware.
- Fix: the evaluator now accepts either structured specifications or the explicit “does not contain more structured specifications” disclosure.
- Final result: 6/6 passed (100%). This is a functional smoke score, not a statistically significant production accuracy benchmark.

## Experiment 012 — Durable auditability

- Scope: product creation/update/delete, knowledge ingestion, order status/delete, and automation execution.
- Result: audit events persisted and were returned by the protected admin endpoint during isolated regression.
- Decision: store compact JSON details with actor, action, resource type, resource ID, and timestamp for operational traceability.
- Limitation: authentication identity is not yet fully propagated as an actor across every admin route; the current admin-key workflow records `admin` and automated jobs record `system`.

## Experiment 013 — 100-question grounding evaluation

- Dataset: exactly 100 deterministic questions over the isolated 50-product catalog, covering seven category searches, seven stock filters, seven budget constraints, seven recommendations, 50 product-detail questions, and 22 named availability questions.
- Initial failures: recommendation requests containing “camera” were routed to detail handling; exact product detail queries could return an unrelated product; named availability queries returned broad stock lists.
- Fixes: recommendation intent precedence, exact product-name relevance bonus, and named-product availability handling.
- Final result: **100/100 passed (100%)**.
- Limitation: this is a deterministic functional benchmark; it does not replace a larger human-reviewed evaluation of live model responses.

## Experiment 014 - Customer account/order-history integration

- Scope: connect optional storefront authentication to the customer identity and ownership-scoped order APIs.
- Result: registration/login controls, signed-token persistence, authenticated checkout headers, owned-order history, sign-out, and expired-session cleanup were added.
- Verification: the isolated smoke suite confirms a second customer sees no foreign orders, cannot retrieve a foreign order, and malformed bearer tokens are rejected; the frontend production build passes.
- Cost result: no paid service, Gemini request, production database, deployment, or external notification was used.
- Limitation: email verification, password recovery, payment integration, and production identity hardening remain future approved scope.

## Experiment 015 - HTTP boundary hardening

- Scope: replace wildcard CORS with configurable origin allowlisting and add browser security response headers.
- Result: local storefront origins are accepted, an unapproved origin does not receive CORS permission, and the API emits nosniff, frame-deny, referrer-policy, and restrictive permissions-policy headers.
- Verification: isolated API smoke passed with the CORS and header assertions; the Gemini contract, 100-case evaluation, frontend build, compile, and diff checks also passed.
- Cost result: no external service, production database, deployment, or paid dependency was introduced.
- Limitation: reverse-proxy TLS/HSTS policy and a distributed gateway/WAF remain deployment-stage concerns.

## Experiment 016 - Order lifecycle and stock safety

- Scope: validate the admin order queue's status transitions, deletion behavior, and audit trail.
- Result: pending orders can transition to completed and back to pending; deleting a pending order restores its reserved stock exactly once; status and delete events are persisted.
- Verification: isolated API smoke passed the transition, inventory, and audit assertions; all AI, build, compile, and diff checks remained green.
- Cost result: no production order, database, deployment, or paid service was touched.
- UI safety result: the admin order queue disables the active order controls and displays `Saving...` during status/delete requests, reducing duplicate mutation risk.

## Experiment 017 - Readiness and request correlation

- Scope: distinguish process health from database readiness and provide traceable request IDs without adding paid observability services.
- Result: `/ready` executes a database probe and returns a structured ready response; responses echo a safe incoming request ID or generate one.
- Verification: isolated API smoke passed the readiness and correlation assertions alongside the full commerce and AI regression.
- Cost result: standard FastAPI/SQLAlchemy middleware only; no external telemetry service was introduced.

## Experiment 018 - Conversation ownership isolation

- Scope: prevent authenticated conversation history and follow-up context from being read or mutated by another identity.
- Result: authenticated conversation creation stores `user_id`; reads and chat turns reject foreign/anonymous access to owned conversations; guest conversations still work without authentication.
- Verification: isolated API smoke passed authorized, foreign, and unauthenticated access assertions; all AI, frontend build, compile, and diff checks remained green.
- Cost result: local SQL/HTTP authorization only; no new service or paid dependency was introduced.

## Experiment 019 - Accessibility baseline

- Scope: improve keyboard and assistive-technology discoverability in the storefront's primary interaction path.
- Result: added skip navigation, labeled form controls, live chat announcements, and semantic account/order/comparison dialogs.
- Verification: frontend production build passed and the backend regression remained green.
- Limitation: a full WCAG audit, screen-reader matrix, and automated axe-style scan remain later quality work.

## Experiment 020 - Client failure resilience

- Scope: prevent indefinite request spinners and blank-page failures in the browser client.
- Result: API calls abort after a configurable timeout and unexpected React render errors show a safe refresh screen.
- Verification: frontend production build passed; API smoke and static compile/diff checks remained green.
- Limitation: true network chaos testing and browser-level fault injection remain future quality work.

## Experiment 021 - Automation retry/backoff

- Scope: make the low-stock monitor resilient to transient database/processing failures without introducing a paid worker service.
- Result: bounded retries, configurable linear backoff, actual attempt counts, durable failed-job records, and audit events were added.
- Verification: synthetic retry tests passed for recovery on attempt three and terminal failure after three attempts; API smoke and AI/build checks remained green.
- Cost result: local synchronous retry policy only; scheduler remains opt-in and disabled by default.

## Experiment 022 - Local performance baseline

- Scope: establish a repeatable zero-cost latency baseline for grounded chat fallback behavior.
- Dataset/runtime: 30 sequential `show phones in stock` requests against a temporary seeded SQLite database with Gemini disabled.
- Result: p50 **10.83 ms**, p95 **15.68 ms**, maximum **20.92 ms**.
- Interpretation: these values measure local deterministic fallback latency only; they do not represent production concurrency, network, Gemini, PostgreSQL, or Render performance.

## Experiment 023 - Secret-safety cleanup

- Scope: remove misleading hardcoded credentials and make the auxiliary MCP admin integration fail closed.
- Result: README/setup documentation now uses private-key placeholders; the admin UI requires only the environment-provided API key; MCP admin operations require an explicitly set environment variable.
- Verification: repository secret-pattern scan found no live credential; API smoke, performance smoke, frontend build, compilation, and diff checks passed.

## Experiment 024 - Payment safety preview

- Decision: do not process real payments or embed a live gateway in the current zero-cost project.
- Result: checkout now shows a non-functional gateway preview with prominent warnings, no payment fields, and an explicit `Create demo order — no payment` action. The confirmation screen repeats that no money was collected.
- Safety: no gateway SDK, payment API, card/UPI input, live key, or external payment request was added.
- Verification: frontend production build and API smoke passed. Controlled-browser verification was attempted but local ports timed out, so live browser rendering remains unverified for this change.

## Experiment 025 - Production configuration fail-safe

- Scope: stop unsafe production startup configurations before they create tables or accept traffic.
- Result: production mode now rejects SQLite, placeholder secrets, wildcard CORS, and disabled rate limiting; development mode remains unchanged.
- Verification: configuration guard tests passed for unsafe and safe settings; API smoke, frontend build, compilation, and diff checks passed.
- Limitation: deployment platform secret injection and managed-database provisioning still require explicit deployment-stage configuration.

## Experiment 026 - Local hybrid RAG ranking

- Scope: improve lexical retrieval ranking without adding a paid embedding API or heavyweight vector database.
- Result: deterministic hashed token/character-trigram vectors are combined with lexical overlap; retrieval exposes both component scores and preserves source attribution.
- Verification: isolated RAG smoke passed, 100-case AI evaluation remained 100/100, performance smoke passed, and the frontend build remained green.
- Limitation: this is not semantic embedding retrieval; production-quality recall still needs a human-reviewed corpus and an approved embedding/vector-store decision.

## Experiment 027 - Admin role token

- Scope: add a short-lived role-token path without exposing or committing admin credentials and without breaking the existing API-key path.
- Result: `/auth/admin/token` exchanges a valid configured API key for a signed `admin` bearer token; protected admin routes accept either credential form.
- Verification: isolated smoke passed token issuance and protected order access; configuration, AI, frontend build, compile, and diff checks remained green.
- Limitation: admin user provisioning, multi-admin accounts, revocation, and MFA remain future identity work.

## Experiment 028 - Durable notification outbox

- Scope: create a reliable, zero-cost event boundary for future notifications without sending external messages.
- Result: order and low-stock automation mutations persist pending outbox events with aggregate IDs, payloads, status, and attempt counters; admins can inspect the ledger.
- Verification: isolated smoke passed all event-type assertions; automation retry, 100-case AI, frontend build, compilation, and diff checks passed.
- Limitation: no email, SMS, push, webhook delivery, worker claiming, or retry delivery loop is enabled.

## Experiment 029 - Bounded API listings

- Scope: reduce unbounded database reads for growing catalogs, orders, audit history, automation jobs, and outbox events.
- Result: list endpoints support validated `limit` and `offset` parameters with conservative defaults and maximum page sizes; existing callers continue to receive list-shaped responses.
- Verification: catalog pagination regression passed and all API/AI/build/compile/diff checks remained green.

## Experiment 030 - Token security regression

- Scope: directly verify the cryptographic authentication boundary rather than relying only on endpoint smoke tests.
- Result: scrypt password verification, wrong-password rejection, signed-token tampering rejection, expiration, customer claims, and admin-role claims all passed.
- Cost result: pure local standard-library cryptography; no network or external identity provider was used.

## Experiment 032 - No-send notification lifecycle

- Scope: complete the local outbox lifecycle without risking external communication.
- Result: a bounded admin preview worker claims pending events, increments attempts, and marks them `previewed` with a processed timestamp. It performs no delivery.
- Verification: isolated smoke passed event lifecycle assertions; authentication, automation, AI, build, compile, and diff checks passed.
- Limitation: real provider delivery, worker leasing, retry scheduling, and dead-letter handling remain intentionally unconfigured.

## Experiment 033 - Concurrent request smoke

- Scope: test request concurrency separately from application startup concurrency.
- Initial failure: 16 simultaneous `TestClient` lifespans attempted SQLite table creation and collided.
- Fix: use one application lifespan with eight concurrent request workers; this matches the normal single-process server lifecycle.
- Result: 16/16 batches returned HTTP 200 for health, paginated catalog, and chat requests.
- Limitation: this is not a capacity or stress benchmark; production concurrency still requires deployment-specific load testing.

## Experiment 034 - Release gate documentation

- Scope: consolidate the final local verification gates and production prerequisites.
- Result: added a release checklist and removed default-looking admin-key values from Docker/Postman/MCP/setup examples.
- Verification: final API, security, AI, concurrency, frontend build, compilation, and diff checks remained green.

## Experiment 035 - Demo-payment safety contract

- Initial failure: the first static guard flagged the legitimate safety warning text mentioning card numbers/CVV.
- Fix: distinguish explanatory warning words from actual SDK and input-field identifiers.
- Result: the corrected contract test guards against gateway/card-field introduction while allowing the warning users must see.

## Experiment 036 - Accessibility contract guard

- Scope: prevent regressions in the implemented keyboard and assistive-technology baseline.
- Result: a source contract test verifies skip navigation, labeled chat input, live chat region, semantic dialogs, and modal labeling.
- Verification: accessibility contract, payment safety contract, frontend build, API smoke, authentication security, compilation, and diff checks passed.
- Limitation: this guard does not replace a full WCAG audit or real screen-reader matrix.

## Experiment 031 - Technical delivery documentation

- Scope: consolidate implementation decisions, safety boundaries, verification evidence, and demo steps for handoff/interview preparation.
- Result: added a technical handbook and runnable demo runbook without introducing code or external dependencies.
- Verification: documentation reflects the current 100/100 deterministic AI score, local performance baseline, demo-only payment decision, and explicit production limitations.

## Experiment 005 — Conversation follow-up grounding

- Failure: a persisted follow-up question could select an unrelated product because prior product IDs were not stored.

- Root cause: conversation history contained text but not structured result context.
- Fix: assistant messages now persist product IDs; cheaper/most-expensive follow-ups resolve against that set.
-
## Experiment 037 - Live browser verification boundary

- Scope: run the isolated backend/frontend together and verify the current storefront through a browser.
- Result: backend and Vite both started successfully on temporary isolated ports; the in-app browser timed out because localhost is not routable from its separate sandbox.
- Root cause: browser/network isolation, not an application startup or test failure.
- Verification: application startup logs were clean; previously recorded API, frontend safety/accessibility, build, performance, concurrency, and deterministic AI checks remain passing.
- Limitation: the newest browser pass is not certified until a browser surface with access to the host-local ports is available.
- Verification: isolated test passed with the cheaper phone returned at ₹21,999; browser follow-up path was rechecked after the fix.
# Experiment 033 - Category switch and viewport scroll regression

- Hypothesis: a prior category in the transcript and an activity-animation-triggered `scrollIntoView` were causing the observed laptop answers and page jumps.
- Change: route deterministic catalog intent from the current request only; retain context only for the Gemini prompt. Replace document-level auto-scroll with chat-panel-local scrolling triggered by message changes.
- Verification: frontend production build passed; accessibility contract passed; demo-payment safety contract passed; `git diff --check` passed. The project virtual-environment evaluation runner was started but hung during app startup and was stopped without touching production data, so a live AI accuracy claim is intentionally not made from that run.
- Expected result: a new `show me phones` request returns only phone products even after a laptop request, and scrolling the outer page no longer gets pulled back by the assistant's activity animation.
# Experiment 034 - Expired chat-session recovery

- Hypothesis: stale browser authentication state, rather than assistant intent logic, caused repeated chat failures after one token rejection.
- Change: retry one failed chat turn without the expired customer token after clearing local customer-session state and the stale conversation ID.
- Safety: the backend continues to reject invalid credentials with HTTP 401; recovery is client-side and does not weaken protected order or account endpoints.
- Expected result: a visitor with an expired token receives the requested catalog answer instead of needing a page refresh or manual sign-out.
# Experiment 035 - Independent category clauses

- Query: `show highest priced laptops and lowest priced phones`.
- Change: split only when every conjunction-separated clause contains a recognized product category; route each clause through the existing grounded catalog logic and merge product IDs without duplicates.
- Expected result: one response contains two independently filtered sections and cards from both categories. Single-category requests with multiple constraints remain unsplit.
# Experiment 036 - Fresh category intent beats prior product memory

- Reproduction: ask for cheapest products from all categories, then ask for the cheapest phone and costliest laptop.
- Failure: the second request returned the prior cheapest earbuds because the conversational comparison shortcut ran before new category routing.
- Fix: named categories take precedence over prior comparison context; all-category price queries select one cheapest/costliest product per catalog category.
- Expected result: the first turn returns one product from each category, and the second returns phone and laptop cards only.
# Experiment 037 - Stateless-by-default conversational routing

- Hypothesis: implicit history reuse was causing unrelated new questions to inherit old product cards.
- Change: only build the Gemini context prompt and prior-product shortcut when the user explicitly references prior results or the conversation. All other turns use the current request as the complete intent.
- Expected result: asking for phones after headphones returns phones, while `which is cheaper among these phones?` intentionally compares the prior phone results.

# Experiment 038 - Five-category clause extraction

- Query: `now show me the highest priced phone, lowest priced laptop, mid range watch, best camera and highest capacity power bank having lowest price`.
- Failure: category detection saw the first category and generic search returned only the final accessory match.
- Change: category-anchor splitting handles commas and final conjunctions; `watch` and `power bank` aliases are recognized; mid-range selection uses the category median price; power-bank capacity is extracted from grounded `mAh` descriptions.
- Expected result: one response contains phone, laptop, smartwatch, camera, and accessory results, including PixelPeak Ultra, ThinkLite 15, UrbanWatch 2, and PowerBank Pro 20K.

## Experiment 039 — Expanded category coverage

The original seven categories became fifteen. The new collection supplies category
aliases for deterministic search and Gemini tool routing. The camera keyword by
itself used to trigger a single-item lookup. It now needs a named product for
that shortcut. A second risk came from interpreting SSD storage on a laptop as
an extra product. The category matcher keeps this phrase with the laptop.
Gemini searches for one of several named categories now respect the specific
tool request instead of forcing the same category onto every call.

In isolated SQLite, the expanded test passed 20 chat queries including one result
per category, a combined tablet/monitor/TV request, speaker budget filtering and
laptops with SSD storage. A direct tool test returned televisions for the TV
portion of a monitor/TV query. The existing evaluations passed 12/12 and 100/100.
The first API smoke run failed because its implicit cheaper follow-up contradicted
explicit-only history. The revised prompt names the prior phones. The first
Gemini contract run failed because the mock client rejected http_options.
The mock now verifies the timeout, single attempt and category prompt.
No external model calls were made. These results measure deterministic routing
and a mocked contract, not live Gemini accuracy.

## Experiment 040 — Multi-category query with compatibility wording

Reproduced the reported question requesting a battery-focused phone, low-range
power bank, TV, speaker, and a watch that connects to phones. Initial parsing
recognized phone, TV, speaker, watch, and the compatibility mention of phone;
concatenated `powerbank` was not recognized. The duplicate anchor invalidated
the clause split and let first-category retrieval answer only the phone part.

Added the missing alias, suppressed compatibility-only phone mentions,
collapsed duplicate clause boundaries, and routed recognized multi-category
catalog requests through deterministic per-clause retrieval even when Gemini
credentials are configured. Phone battery selection uses only stated mAh facts
and discloses that not every listing provides comparable capacity data.
Low-range power-bank requests filter to power banks and sort by ascending price.

Result: the exact-question isolated API regression returned all five requested
categories. Focused evaluation passed 12/12 and the wider deterministic suite
passed 100/100. No live Gemini request was sent. These results verify routing
and database grounding, not subjective audio quality, cross-phone compatibility,
or real-world quality absent supporting catalog data.

The first stricter assertion found two more ranking defects: token search let
the word “power” admit a charger as a power-bank result, and the low-range sort
selected the lowest relevance score first. Filtering now requires a power-bank
name/description match, and ranking orders by relevance first then ascending
price. Search text now includes specifications, features, compatibility,
warranty, highlights, advantages, and limitations. After these fixes, the exact
query returned PowerBank Slim 10K, Aura Cinema 65, and Tempo Wave among all five
categories. API smoke, Gemini contract, and expanded catalog checks also passed.

## Experiment 041 — Admin password login without browser API key

Added a password-only admin login route and switched the `/admin` form from the
API key to a password field. The configured password stays in backend environment
configuration, is scrypt-hashed in process memory for verification, and is
rate-limited to five attempts per minute. Success issues the existing short-lived
admin bearer token; the UI stores it only in session storage and uses bearer auth
for protected requests. API-key authorization remains available to scripts.

Isolated API smoke verified valid password sign-in, wrong-password rejection,
and authorized access to the protected orders route. No password value is
recorded here, in source, or in the database. Render's `ADMIN_PASSWORD` secret
still needs to be set by the account owner before hosted password login is
available. No production setting or database was changed during this experiment.
# Experiment 042 — Account overview and customer order context (2026-12-26)

- Goal: make the top-right account action show the signed-in user's account information and current order state.
- Change: introduced `GET /auth/me` with customer-token authorization; the frontend combines this with the already-owned `/orders/me` response and displays account details, order counts, item lines, delivery address, totals, and statuses.
- Privacy: profile response uses `UserRead` and does not include a password hash. Order reads remain filtered by the authenticated user ID.
- Verification: backend API smoke passed, including authenticated profile fields; production frontend build and accessibility contract passed; browser showroom passed with one customer order and its profile/status details visible. A first backend invocation failed because Python's test-file entry point omitted the backend directory from `PYTHONPATH`; rerunning with `PYTHONPATH=.` passed. The first showroom run observed the second hero slide before asserting the initial emerald background, because the newly added timer had already advanced; the assertion was moved before the timer wait, and the full showroom run passed.

# Experiment 043 — Timed featured-product rotation (2026-12-26)

- Goal: automatically advance the featured product every three seconds.
- Implementation: the hero advances through featured catalog entries on a three-second interval and pauses during pointer/keyboard interaction, modal use, or chat mode.
- Verification: the browser showroom waited for and observed an automatic product change, then passed the existing six-viewport, order, account, and 3D viewer checks. No external calls or product data changes were made.
# Experiment 044 — Reuse the featured 3D viewer (2026-12-26)

- Problem: carousel updates appeared to load twice because the keyed viewer was recreated per product, repeating WebGL initialization and poster-to-canvas transition.
- Change: retain one viewer/renderer and call its existing scene update path for each featured product.
- Measurement: production build passed; isolated showroom browser test passed. The same canvas element remained mounted after automatic carousel advance, and the three-second rotation check passed. This verifies renderer reuse in the tested browser environment; it is not a benchmark of every GPU/browser combination.

# Experiment 045 — Live data refresh without changing assistant behavior (2026-12-27)

- Goal: keep catalog, account orders, and admin tables current across open tabs while preserving the existing AI response behavior.
- Implementation: API writes append product/order invalidation records to the existing transactional SQL outbox. A standard server-sent event stream polls that shared outbox at one-second intervals and sends only generic change flags. The frontend then refetches authoritative data through the existing REST API. It does not pass event payloads or historical chat results into the assistant.
- Unchanged AI components: `answer_chat`, Gemini request/tool contract, deterministic multi-intent routing, retrieval, and conversation-context rules were not edited.
- Verification: actual stream iterator test observed a committed product update; isolated API smoke passed; assistant evaluations stayed 12/12 and 100/100; frontend build, accessibility and payment-safety contracts passed; showroom browser flow passed at six viewport sizes, including account/order placement and featured viewer rotation.
- Failed attempts retained: an invocation first pointed to a nonexistent root venv; the correct backend venv requires `PYTHONPATH=.`. Starlette's in-process `TestClient.stream` buffers the indefinite event body, so the streaming test hung; direct iteration of the route's streaming response now verifies the event and closes the generator. First cleanup left SQLite open until the stream generator closed; explicit close and engine disposal made cleanup pass.
- Results/limits: deterministic assistant scores remained 100% on the existing 12-case and 100-case suites; this is regression evidence, not a claim that all possible questions are correct. Live data usually propagates within about one second after a supported API write; direct SQL writes, disconnected clients before reconnect, and host/database delays are outside that guarantee. No external model call or paid realtime provider was used.

