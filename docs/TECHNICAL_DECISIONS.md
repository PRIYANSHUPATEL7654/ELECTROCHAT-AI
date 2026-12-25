# Technical Decisions

## 1. Preserve the existing API while extending it

Existing product, order, chat, admin, Docker, and Render behavior is the compatibility baseline. New capabilities will be additive where practical.

## 2. Keep deterministic fallbacks

Product facts, filters, stock, and order validation must remain database-backed. AI providers may improve language generation, but unavailable providers must not make core catalog behavior unusable.

## 3. Avoid unnecessary paid services

Local SQLite and local retrieval fallbacks remain supported. PostgreSQL/pgvector and external model services are optional deployment capabilities, not assumptions for local development.

## 4. Prefer measured complexity

LangGraph, reranking, streaming, and additional models will only be added when their behavior can be tested and their operational cost is justified.
