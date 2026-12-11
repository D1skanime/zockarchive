---
phase: 72-za-lernwissen-sicher-in-schnellscan-und-identifikation-anwen
plan: "04"
subsystem: metadata-learning
tags: [backend, synthetic-measurement, documentation, scale]
requires:
  - phase: 72-02
    provides: bounded scan-decision policy and candidate cap
provides:
  - disposable 100k synthetic retrieval and ranking measurement
  - documented scan-learning, provider and media ownership contract
affects: [quick-scan, metadata-identification, provider-fallback, media]
tech-stack:
  added: []
  patterns: [tmpdir-only synthetic measurement, static candidate-cap read]
key-files:
  created:
    - backend/tools/phase72_learning_measurement.py
    - docs/analysis/learning-scan-synthetic-measurement.md
  modified:
    - docs/BACKEND_ARCHITECTURE.md
key-decisions:
  - "The scale measurement imports only pure local learner modules and reads the candidate cap statically."
  - "Synthetic observations are documented as bounded-design evidence, never production quality or latency claims."
metrics:
  completed: 2026-12-11
---

# Phase 72 Plan 04: Synthetic scale evidence and architecture contract Summary

A TMPDIR-only 100,000-entry measurement now demonstrates bounded learning retrieval and ranking without touching configured services or durable catalog data.

## Accomplishments

- Added a deterministic command that generates a platform-local synthetic index, retains at most 64 postings per token and ranks at most the production candidate cap of 24 records.
- Recorded JSON observations for index construction, retrieval/ranking latency, process memory, exact reuse, held-out spelling generalization and a sequel contrast.
- Loaded only the pure feature and ranker source modules into an isolated package, avoiding configured application startup, database, Valkey, media and provider access.
- Documented confirmation-only evidence, versioned invalidation, exact/suggestion/open policy, normal provider fallback ownership and the existing provider-media quota and suppression boundary.

## Verification

- Ran `backend/tools/phase72_learning_measurement.py` with a disposable `TMPDIR`.
  - It created 100,000 synthetic entries, reported candidate cap 24 and made zero provider calls or durable writes.
  - Exact reuse produced `igdb:300`; the held-out Dibalo spelling produced a suggestion for `igdb:300` from four retrieved candidates; the Diablo II contrast remained open for insufficient independent evidence.
  - The observed in-process ranking samples were below 2 ms and peak traced allocation was about 71 MiB. These are synthetic observations, not production performance claims.
- `PYTHONPYCACHEPREFIX=<disposable TMPDIR> uv run python -m compileall -q backend/tools/phase72_learning_measurement.py` passed.
- Scoped `trunk fmt` and `trunk check` passed for the measurement and both documentation files.
- No test suite, browser automation, external provider request, durable database, Valkey, media volume or application scan was used.

## Decisions Made

- The command requires its output directory to be beneath `TMPDIR`, preventing a result file from entering application storage accidentally.
- It reads the production candidate cap from the local source AST but does not import the configured metadata package, whose initialization can require deployment configuration.

## Deviations from Plan

### Auto-fixed Issues

1. **[Rule 3 - isolation] Configured metadata package import required an application secret.**
   - **Found during:** Task 1 synthetic command execution.
   - **Fix:** The command now statically reads the candidate cap and dynamically loads only the pure features and ranker modules under an isolated package name.
   - **Outcome:** The measurement remains aligned with the cap and ranker while avoiding configuration, services and secrets.

## Known Stubs

None.

## Self-Check: PASSED

- `backend/tools/phase72_learning_measurement.py` exists in commit `29cdd4148`.
- `docs/analysis/learning-scan-synthetic-measurement.md` exists in commit `29cdd4148`.
- `docs/BACKEND_ARCHITECTURE.md` documentation update exists in commit `b81760e33`.
