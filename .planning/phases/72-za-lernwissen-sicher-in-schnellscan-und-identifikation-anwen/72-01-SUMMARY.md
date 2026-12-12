---
phase: 72-za-lernwissen-sicher-in-schnellscan-und-identifikation-anwen
plan: "01"
subsystem: metadata-learning
tags: [backend, sqlalchemy, alembic, bounded-retrieval]
requires: []
provides: [platform-local-candidate-projection, derived-state-version]
affects: [manual-metadata-confirmation, future-scan-resolution]
tech-stack: [Python, SQLAlchemy, Alembic]
key-files:
  created:
    - backend/handler/metadata/learning/candidates.py
    - backend/alembic/versions/0162_metadata_learning_candidates.py
  modified:
    - backend/models/metadata_learning.py
    - backend/handler/metadata/learning/repository.py
    - backend/endpoints/roms/manual_match.py
decisions:
  - "Candidate retrieval is limited to 24 token-indexed rows per platform."
  - "Only active explicit confirmation events with a provider-backed selected title enter the projection."
metrics:
  duration: "completed in execution wave 1"
  completed: 2026-12-11
---

# Phase 72 Plan 01: Candidate Projection Summary

The manual-learning repository now rebuilds a provider-qualified, platform-local candidate projection and invalidation version together with exact links and ranker coefficients.

## Implementation

- Added candidate and inverted-token persistence with provider-qualified target indexes and a migration from the existing learning schema.
- Added deterministic token-first retrieval capped at 24 candidates. Roman ordinal lookup tokens map to their numeric equivalent only for retrieval; the raw title remains available for later conflict-aware ranking.
- Rebuilds delete and rematerialize candidate rows in the existing transaction from active `CONFIRM` events only. Retraction therefore removes the affected context projection and advances the derived-state version once.
- Manual confirmations retain the selected persisted title alongside feature evidence. Existing historical IDs are not backfilled or treated as evidence.

## Verification

- `PYTHONPYCACHEPREFIX=/tmp/za72-python-cache uv run python -m compileall -q ...` passed for every modified backend module and migration.
- Scoped `trunk fmt` and `trunk check` passed for the seven changed files. The migration is intentionally excluded from Trunk's mypy integration.
- A disposable in-memory SQLite demonstration used only `/tmp` configuration and data. It showed platform 1 retrieves the Dibalo/Diablo III candidate while platform 2's Diablo IV evidence is excluded, then confirmed that revoking the platform-1 event removes its candidate projection.
- Alembic offline rendering was attempted without contacting a database. It reaches the historical `0009_models_refactor` offline reflection limitation before this migration, so this plan did not claim an upgrade/downgrade execution. The new migration was compiled and hand-reviewed; durable Dev data was not touched.

## Deviations from Plan

### Auto-fixed Issues

1. [Rule 1 - Bug] Initialized the derived-state counter before its first flush.
   - A new SQLAlchemy model-state object has not received its column default before `_rebuild` increments it.
   - The rebuild now advances from zero explicitly, preserving monotonic invalidation.

2. [Rule 2 - Critical evidence provenance] Stored the selected persisted title with a manual confirmation.
   - The new projection must not invent a provider title or use an arbitrary search term.
   - The successful manual persistence result supplies the retained selected title, while the original filename remains the canonical source context.

## Known Stubs

None.

## Self-Check: PASSED

- Created files exist: `backend/handler/metadata/learning/candidates.py`, `backend/alembic/versions/0162_metadata_learning_candidates.py`.
- Implementation commit exists: `c6bb65f5a`.
