---
title: Restore Phase 85 runtime module line limits
type: quick
status: in_progress
---

# Phase 85 line-limit repair

## Scope

Restore the 450-line runtime-file gate for the four Phase 85 modules without
changing their externally visible behavior, persistence semantics, provider
requests, or catalog package contract. Each extraction follows an existing
domain boundary and keeps the public import path stable through focused
re-exports where callers already depend on it. No tests, runtime services,
browser harnesses, external providers, databases, Docker, or NAS resources are
used before live acceptance.

## Steps

1. Split `backend/handler/metadata/learning/repository.py` at the transactional
   evidence-lifecycle boundary: retain `MetadataLearningRepository` as the
   public orchestration interface, while moving the retraction/event-copy and
   materialized-learning-state rebuild mechanics to a focused learning module.
   Preserve idempotency, provider-qualified replacement, derived-link rebuild,
   and learner input behavior exactly.

2. Split `backend/handler/metadata/learning/scan_decision.py` at the bounded
   query-variant boundary. Keep `ScanDecisionResolver` and its result contract
   as the stable consumer interface; move the data-only variant construction,
   transliteration, deduplication, and provider-safe lookup preparation into a
   focused helper module. Preserve the existing caps, UNMATCHED-only policy,
   identity gates, evidence precedence, and cache-facing values.

3. Split `backend/handler/metadata_catalog/package.py` at the transport-schema
   boundary. Move package DTOs and their field validators into a dedicated
   schema module, then re-export the existing public DTO names from
   `package.py`. Keep package parsing, byte/depth limits, private-path
   protection, evidence-key construction, and whole-package validation in the
   boundary module so importers retain one validation entry point and schema-2
   semantics do not fork.

4. Split `backend/handler/metadata_catalog/rom_resolution.py` at the active
   community-evidence projection boundary. Move the evidence snapshot types,
   validity-window handling, provider-namespace filtering, retraction checks,
   and cache invalidation token construction into a focused module; retain
   stable re-exports from `rom_resolution.py`. Keep the accepted ROM/component
   catalog metadata projection together, so local-value precedence and text
   resolution remain one source of truth.

5. Inspect imports and documentation references for the extracted ownership
   boundaries, run only static formatting/type or compile checks allowed before
   UAT, inspect `git diff --check` and the exact four line counts, update the
   Quick Task entry in `STATE.md`, write `SUMMARY.md`, and commit the complete
   repair with a German commit subject. Do not add, weaken, or execute tests.

## Acceptance criteria

- `repository.py`, `scan_decision.py`, `package.py`, and `rom_resolution.py`
  are each at most 450 physical lines.
- Existing imports continue to expose the repository, decision, catalog DTO,
  and community-evidence interfaces without duplicate implementations.
- Extracted modules each own one cohesive lifecycle, query, schema, or
  projection concern; no parallel policy or resolver is introduced.
- Static checks and diff inspection pass, while tests and prohibited runtime
  resources remain untouched.
