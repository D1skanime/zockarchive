---
title: Restore Phase 85 runtime module line limits
status: complete
date: 2026-12-24
---

# Phase 85 line-limit repair

## Result

The four runtime modules rejected by the quality gate are now below the
450-line limit without changing their public contracts or runtime behavior.

- `repository.py` is 327 lines. Its event-retraction and materialized learner
  rebuild mechanics now live in `evidence_lifecycle.py`; the repository keeps
  its public orchestration API and re-exports the existing evidence value type.
- `scan_decision.py` is 377 lines. Bounded provider-safe query construction is
  now owned by `query_variants.py`; the resolver remains the stable decision
  and cache consumer.
- `package.py` is 292 lines. Package DTOs and field validation now live in
  `package_schema.py`, while the established package-boundary imports remain
  available through re-exports.
- `rom_resolution.py` is 325 lines. Active community-evidence snapshot
  projection now lives in `community_evidence_projection.py`, with the
  established snapshot interfaces re-exported by the resolver module.

The extractions follow lifecycle, query, schema, and projection boundaries.
They do not add a second resolver, alter persistence, change provider request
behavior, or change the catalog package contract. Existing architecture
documentation remains accurate because the runtime responsibilities are
unchanged; this repair only places them in focused modules.

## Verification

- Confirmed the exact four line counts are at most 450.
- Ran `uv run python -m compileall -q backend/handler/metadata/learning backend/handler/metadata_catalog`.
- Ran scoped `trunk check` for the eight changed production modules.
- Ran `git diff --check`.

No tests were created or executed. No browser, provider, database, Docker,
Portainer, NAS, deployment, merge, push, or release action occurred.
