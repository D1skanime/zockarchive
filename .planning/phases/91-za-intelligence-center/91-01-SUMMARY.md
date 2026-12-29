---
phase: 91-za-intelligence-center
plan: "01"
status: implemented
---

# Plan 91-01: Review Projection

Added mapped-ROM review cases, bounded scan observations, daily aggregate records, private evidence references and catalog-generation tokens. The canonical scan result saves a small recovery copy and appends the larger bounded diagnostic outbox entry in a savepoint. The independent low-priority worker projects outbox records, reconciles authoritative manual evidence in bounded pages, detects stale enqueue failures, and retains explicit unavailable counts. Older observation payloads are compacted while preserving daily aggregates and idempotency keys; outbox cleanup retains failed entries longer than successful ones. Manual learning remains authoritative and is not created by review projection.

The design and implementation are subject to the remaining API, authorization, concurrency, query-plan, measurement and human acceptance work in plans 02-07. Catalog tokens are present only when a stable resolver snapshot exists; missing provenance and truncated details must be represented honestly. Evidence IDs are private and require source-ROM visibility checks before exposure.

Verification performed: scoped Trunk passed for the affected files, Python compilation used a temporary pycache, and Alembic offline SQL generation completed for MariaDB, MySQL and PostgreSQL with synthetic temporary configuration. Alembic lists 0174 as the only head. Offline generation does not prove migration execution, query plans or concurrent behavior. No tests, test suites, browser, live provider calls, deployment or NAS access were performed.
