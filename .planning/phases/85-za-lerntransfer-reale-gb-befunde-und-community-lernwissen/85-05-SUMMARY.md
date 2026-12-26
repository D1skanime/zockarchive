---
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
plan: 05
subsystem: metadata-catalog
tags: [catalog, community-evidence, learning, migration]
requires:
  - plan: 85-01
    provides: provider-qualified personal learning links
provides:
  - schema-2 bounded portable community evidence DTOs
  - generation-local community identity and evidence persistence
  - versioned read-only active-generation evidence snapshot
affects: [85-02, 85-06]
tech-stack:
  added: []
  patterns: [strict-pydantic-dtos, generation-local-projection, cache-version-token]
key-files:
  created:
    - backend/alembic/versions/0173_catalog_learning_evidence.py
  modified:
    - backend/models/metadata_catalog.py
    - backend/handler/metadata_catalog/package.py
    - backend/handler/metadata_catalog/importer.py
    - backend/handler/metadata_catalog/rom_resolution.py
    - backend/handler/database/metadata_catalog_handler.py
    - docs/METADATA_CATALOG.md
    - docs/BACKEND_ARCHITECTURE.md
key-decisions:
  - Community evidence remains a generation-local suggestion and never writes personal events or links.
  - Evidence keys use portable semantic inputs so repeated imports cannot add independent proof weight.
  - Snapshot consumers must use generation ID and projection version as cache invalidation tokens.
verification:
  - git diff --check
  - PYTHONPYCACHEPREFIX=$TMPDIR/za-85-05-pycache uv run python -m compileall for changed backend modules and migration
  - trunk check for changed backend modules, migration, and documentation
---

# Phase 85 Plan 05 Summary

Implemented schema-2 community catalog evidence without changing local personal
learning events, ROM links, provider data, or runtime resources.

## Delivered

- Added strict, bounded schema-2 DTOs for portable stable identity, provider
  target, original naming context, provenance, validity, conflict, and
  retraction fields. Unknown fields are rejected and evidence is forbidden in
  schema-1 packages.
- Added a deterministic semantic evidence key and duplicate-key rejection for a
  package. The DTO surface does not admit local ROM/user IDs, paths,
  credentials, media payloads, arbitrary objects, or model coefficients.
- Added generation-local identity-link and evidence tables plus the reviewed
  cross-dialect migration `0173_catalog_learning_evidence`.
- Extended staging and delta materialization so evidence is copied into a new
  inactive generation and never becomes a personal confirmation.
- Added a read-only active-generation, namespace/platform/provider-qualified
  snapshot for the later evidence merger. It filters tombstoned, conflicted,
  and retracted evidence and returns the generation ID plus projection version.
- Activation, rollback, and explicit inactive-generation failure advance the
  community projection version. No lifecycle method mutates personal learning
  rows or local catalog links.
- Documented the package allow-list, trust and staging boundary, cache token,
  media-reference limitation, precedence rules, reversibility, and absence of
  a public publication service.

## Verification

- `git diff --check` passed.
- Focused `compileall` passed with a temporary bytecode cache outside the
  repository. The initial default-cache invocation could not write an existing
  protected Alembic `__pycache__` directory, so it was repeated with
  `PYTHONPYCACHEPREFIX` and succeeded.
- Focused `trunk check` passed. Trunk reported only that the new Alembic file is
  intentionally ignored by its mypy integration.
- No tests were written or run. No database, Docker, browser, provider, NAS, or
  deployment action was performed.

## Follow-up boundary

Plan 85-02 must consume only `get_active_community_evidence_snapshot()` through
its evidence merge boundary and include both returned cache-token fields. Plan
85-06 owns the reviewed export/import operator surface; this plan deliberately
does not create packages or a publication service.
