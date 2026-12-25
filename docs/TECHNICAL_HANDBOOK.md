# ElectroChat AI Technical Handbook

## Purpose

ElectroChat AI is a zero-cost electronics storefront with a grounded product assistant, customer accounts, carts, demo-only checkout, local document retrieval, admin operations, automation, auditability, and deployment guardrails.

## Architecture

- Frontend: React, Vite, Tailwind CSS, browser `fetch` API.
- Backend: FastAPI, SQLAlchemy, Pydantic Settings, Uvicorn.
- Development database: isolated SQLite.
- Production database option: PostgreSQL through the existing SQLAlchemy/psycopg dependency.
- AI: Gemini-compatible integration with deterministic local fallback when no key is configured.
- Retrieval: persistent document chunks, lexical overlap, and deterministic local hashed-vector ranking.
- Automation: durable jobs, opt-in scheduler, bounded retries/backoff, audit events, and an outbox ledger.

## Trust boundaries

1. Product facts and stock come from the database.
2. AI responses are grounded through catalog retrieval and explicit missing-data disclosure.
3. Customer-owned conversations and orders require signed customer tokens.
4. Admin routes accept the configured API key or a short-lived signed admin role token.
5. The payment screen is a demo preview only. No payment SDK, card field, UPI field, payment API, or real transaction exists.
6. Outbox events are persisted locally but are not delivered externally.

## Security controls

- Scrypt password hashing.
- HMAC-signed expiring bearer tokens.
- Customer ownership checks for carts, orders, and authenticated conversations.
- Constant-time admin-key comparison.
- Configurable in-memory rate limiting.
- Allowlisted CORS.
- Security response headers.
- Request correlation IDs.
- Production startup validation for database, secrets, CORS, and rate limiting.
- Additive compatibility upgrades; no destructive migration is performed automatically.

## Test evidence

- API smoke: passed.
- Authentication security: passed.
- Configuration validation: passed.
- Automation retry: passed.
- Gemini SDK contract: passed without network access.
- Deterministic AI evaluation: 6/6, 100%.
- Expanded AI evaluation: 100/100, 100%.
- Performance baseline: 30 local deterministic chat requests, approximately 10–16 ms p50/p95 in recent runs.
- Frontend production build: passed.
- Python compilation and diff checks: passed.

## Safe demo flow

1. Start the isolated backend and frontend.
2. Ask the assistant for products, stock, prices, or recommendations.
3. Use comparison to inspect catalog facts.
4. Open `Order now` and enter non-sensitive contact details only.
5. Review the clearly marked Gateway Preview.
6. Never enter payment credentials: the project cannot process payments.

## Production decision log

- Real payments are intentionally not enabled.
- Paid embedding, OCR, messaging, and notification services are intentionally not enabled.
- Production startup rejects unsafe configuration combinations.
- Deployment remains pending explicit approval and final environment configuration.

## Remaining production work

- Dedicated admin user provisioning, MFA, and revocation.
- Approved OCR/vector-store selection and human-reviewed retrieval evaluation.
- Notification delivery worker and provider configuration.
- Full browser E2E, WCAG, concurrency, security, and disaster-recovery testing.
- Durable managed database and final deployment validation.
