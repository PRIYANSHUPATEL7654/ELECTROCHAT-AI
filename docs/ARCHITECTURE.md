# ElectroChat AI Architecture

## Current target shape

```text
React UI
  | REST/SSE
FastAPI API
  |-- auth and authorization
  |-- product/catalog services
  |-- shopping/cart/order services
  |-- AI orchestration and grounded retrieval
  |-- automation/jobs and observability
  |-- SQLAlchemy persistence
PostgreSQL in production / SQLite in local development
```

The initial implementation will keep the existing API contract stable and add service boundaries around catalog, conversation, shopping, documents, jobs, and analytics. External AI calls remain behind a configurable provider boundary so deterministic local behavior and tests do not require a live API key.
