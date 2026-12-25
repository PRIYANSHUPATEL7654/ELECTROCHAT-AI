# Known Limitations

- Automated backend smoke, AI evaluation, retry, and local performance checks now exist; frontend browser coverage and full security/performance load testing remain incomplete.
- The local admin mechanism is still an API key rather than a dedicated admin user/role/session system. The key comparison is constant-time and the UI no longer contains hardcoded username/password guidance.
- Product specifications are structured JSON and product intelligence fields, but catalog completeness and human data quality review remain outstanding.
- Authenticated conversation history is customer-owned; anonymous conversations remain intentionally shareable by opaque ID for guest compatibility.
- RAG ingestion/retrieval is persistent and local, but embeddings, vector storage, OCR, and background indexing are not implemented.
- SQLite is suitable for local development but is not durable production storage on ephemeral hosting.
- Automation has an opt-in local scheduler and bounded retries/backoff; outbox events, worker isolation, and notifications remain future milestones.
- The local database was backed up while another process held a file lock; the backup size matched, but source and backup hashes could not both be computed.
