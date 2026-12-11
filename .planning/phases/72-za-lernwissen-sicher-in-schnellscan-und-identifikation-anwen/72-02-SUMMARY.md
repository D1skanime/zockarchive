---
phase: 72-za-lernwissen-sicher-in-schnellscan-und-identifikation-anwen
plan: "02"
subsystem: metadata-learning
tags: [backend, metadata, bounded-retrieval, ranking]
requires:
  - phase: 72-01
    provides: provider-qualified platform-local candidate projection
provides:
  - immutable exact, suggestion and open scan decision contract
  - version-keyed bounded candidate resolver with conflict guards
affects: [quick-scan, metadata-identification, provider-fallback]
tech-stack:
  added: []
  patterns: [fail-open versioned decision cache, provider-qualified rank evidence]
key-files:
  created:
    - backend/handler/metadata/learning/scan_decision.py
  modified:
    - backend/handler/metadata/learning/features.py
    - backend/handler/metadata/learning/ranker.py
    - backend/handler/metadata/learning/__init__.py
key-decisions:
  - "A full bounded candidate page is treated as incomplete and therefore open."
  - "An explicit source serial must also be present on a proposed candidate."
requirements-completed: [LEARN-EXACT, LEARN-GENERALIZE, LEARN-GUARDS, LEARN-SCALE]
metrics:
  duration: "about 20 minutes"
  completed: 2026-12-11
---

# Phase 72 Plan 02: Guarded scan decision Summary

The local learner now produces immutable exact, suggestion or open decisions from a version-consistent, platform-bounded candidate projection without calling providers or treating ranks as probabilities.

## Accomplishments

- Added a serializable shared contract that keeps raw source context separate from its normalized lookup key and records provider namespace, rank ordering, separation, reasons, model version and bounded candidate count.
- Added a resolver that reads only the materialized exact link and at most 24 indexed candidates, fails open for missing, stale, changing or capped state, and caches results only under the derived-state version.
- Suggestions require independently distinct source contexts, a trained ranker, a non-dominated leader and a documented rank separation. Exact links remain provider-qualified.
- Corrected hard conflict reason codes for region and language and made an explicit source serial/product code a required candidate match.

## Task Commits

1. **Task 1: Define a shared immutable scan-decision contract** - `89b2bf985` (feat)
2. **Task 2: Implement guarded bounded decision evaluation** - `89b2bf985` (feat)

## Verification

- `PYTHONPYCACHEPREFIX=/tmp/za72-python-cache uv run python -m compileall -q` passed for all four changed learning modules.
- Scoped `trunk check` passed for those modules.
- An isolated in-process demonstration loaded only local source modules and synthetic candidates. The held-out `Dibalo.3.ripper.of.soul` variant became a suggestion for provider-qualified ID `igdb:300`, with independent evidence count 2 and rank separation 0.728 from `igdb:200` and `igdb:400`. The latter candidates represented Diablo II and IV contrasts and each had only one independent context.
- The same source with serial `AB1234` stayed open with `conflicting_serial`; an active exact context link returned `exact`. No database, browser, external provider or test suite was used.

## Decisions Made

- A page at the candidate cap is open because a bounded query cannot prove it contains every relevant alternative.
- The resolver does not apply metadata or media. A future consumer must validate the returned provider-qualified target through the existing provider path.

## Deviations from Plan

### Auto-fixed Issues

1. **[Rule 1 - Guard correctness] Explicit serial missing from a candidate was compatible.**
   - **Found during:** Task 2 local demonstration.
   - **Fix:** Product-code comparison now requires equality whenever either side contains a serial, so the decision is open instead of a suggestion.
   - **Files modified:** `backend/handler/metadata/learning/features.py`.
   - **Verification:** The isolated `AB1234` case returns `open` with `conflicting_serial`.
   - **Committed in:** `89b2bf985`.

## Known Stubs

None.

## Next Phase Readiness

Plan 03 can consume `ScanDecisionResolver` before the existing provider fallback. It must preserve its provider-resolution validation and remain the only path that applies metadata or media.

## Self-Check: PASSED

- Created resolver exists at `backend/handler/metadata/learning/scan_decision.py`.
- Implementation commit `89b2bf985` exists.
