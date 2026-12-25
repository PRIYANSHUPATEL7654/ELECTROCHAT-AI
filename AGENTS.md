# ElectroChat AI Development Guide

## Scope

This repository is the ElectroChat AI implementation. Preserve the existing storefront, product catalog, order flow, Gemini integration, and deployment compatibility while extending the platform incrementally.

## Safety rules

- Never commit secrets, local `.env` files, database files, credentials, or production data.
- Use isolated development/test databases for schema work and tests.
- Do not access or modify production infrastructure without explicit approval.
- Do not push or deploy without explicit approval.
- Record implementation and verification evidence in `docs/`.

## Validation

Prefer focused backend tests, frontend build checks, API contract tests, and end-to-end smoke checks. Report features as verified only when a repeatable check exists.
