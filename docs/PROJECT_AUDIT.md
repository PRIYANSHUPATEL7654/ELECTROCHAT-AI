# Project Audit

## Baseline

- Repository: `C:\MY DATA\GITHUB DATA\ELECTRONICS CHATBOT STORE`
- Working branch: `feature/electrochat-ai-automation`
- Existing uncommitted changes are preserved in backend AI/database/main/dependencies and frontend styling/entry files.
- A timestamped local checkpoint exists outside the repository.

## Architecture

- React/Vite/Tailwind single-page frontend with storefront and admin views.
- FastAPI backend with SQLAlchemy models and Pydantic request/response schemas.
- SQLite local database; SQLAlchemy configuration can target PostgreSQL.
- Gemini integration in `backend/app/ai.py`, with product search, lookup, comparison, tool rounds, and deterministic fallback.
- MCP adapter in `mcp-server/mcp_server.py` calling the REST API.
- Dockerfiles, Compose, Render Blueprint, and Postman assets are present.

## Current capabilities

- Product listing, filtering, detail lookup, admin CRUD.
- Order creation with stock validation and decrement.
- Admin order listing, status changes, deletion, and pending-stock restoration.
- Chat responses with product cards and suggestions.

## Current gaps

- No automated tests or CI workflow.
- No migrations; startup uses `create_all`.
- Admin access is API-key based; no customer identity or role system.
- Product model lacks structured specifications and document references.
- No persistent conversation memory, cart, checkout approval, RAG, workflow engine, support tickets, analytics, or evaluation dashboard.
- CORS is permissive and rate limiting/audit logging are not present.
