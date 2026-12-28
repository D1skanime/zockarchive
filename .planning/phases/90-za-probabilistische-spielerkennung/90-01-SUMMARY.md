---
phase: 90-za-probabilistische-spielerkennung
plan: "01"
subsystem: metadata-learning-evaluation
tags: [offline-evaluation, fixture, provenance, resolver-replay]
requires:
  - phase: 89-za-lernpfad-stabilisieren-und-skalieren
    provides: Bounded, versioned learning and resolver reference
provides:
  - Immutable contracts for a four-arm offline comparison
  - Privacy-safe, identity-partitioned fixture and resolver replay expectations
affects: [phase90-evidence, phase90-evaluator, phase90-calibration]
tech-stack:
  added: []
  patterns: [frozen dataclasses, synthetic fixture provenance, resolver replay]
key-files:
  created:
    - backend/handler/metadata/learning/phase90_contracts.py
    - backend/tools/phase90_learning_evaluation_fixture.json
  modified: []
key-decisions:
  - "Ordinal ranks remain explicitly separate from calibrated probabilities."
  - "The fixture stores only synthetic contexts and target digests, never provider payloads or source paths."
patterns-established:
  - "All comparison arms share the same candidate revision, catalog generation, model reference, seed and held-out basis."
  - "Resolver outcomes are frozen independently of candidate ordering diagnostics."
requirements-completed: [ZA-SCALE-C-REFERENCE, ZA-SCALE-C-EVALUATION]
duration: 14min
completed: 2026-12-28
---

# Phase 90 Plan 01: Frozen Offline Comparison Summary

**Immutable four-arm experiment contracts and a synthetic, split-safe resolver replay fixture for the existing LocalLearningRanker reference.**

## Performance

- **Duration:** 14 min
- **Completed:** 2026-12-28
- **Tasks:** 2/2
- **Files modified:** 2

## Accomplishments

- Added immutable offline value contracts for experiment arms, evidence lifecycle and origin, split-safe identities, protected review reasons, candidates and expected resolver outcomes.
- Kept ordinal rank values explicitly distinct from separately calibrated probabilities.
- Added a versioned Phase 90 fixture with identical frozen conditions for reference, no-transfer, personal, and personal-plus-verified-community arms.
- Recorded synthetic train, calibration and held-out provenance, explicit negative evidence, lifecycle state, protected conflicts, exact and alias strata, representative non-queue metadata, review effort, and resolver replay expectations.

## Task Commits

1. **Task 1: Define frozen offline experiment contracts** - `e3483834f` (feat)
2. **Task 2: Extend the reviewed fixture with immutable comparison conditions** - `53ac4a22a` (feat)

## Files Created/Modified

- `backend/handler/metadata/learning/phase90_contracts.py` - Immutable, privacy-safe contracts for fixture-only comparison and resolver replay.
- `backend/tools/phase90_learning_evaluation_fixture.json` - Synthetic frozen manifest, split records and expected resolver outcomes.

## Decisions Made

- Used `ScanDecisionLevel` only as the expected offline replay vocabulary. The module does not create a resolver, alter `ScanDecision`, or add a scanner integration.
- Stored only synthetic source-context tokens and SHA-256-shaped target/context digests, so later tooling can replay bounded fixture data without private source information.
- Kept exact-catalog and alias cases in explicit strata, outside learned-transfer metric claims.

## Verification

- Passed: `cd backend && uv run python -m compileall handler/metadata/learning/phase90_contracts.py`
- Passed: `cd backend && uv run python -m json.tool tools/phase90_learning_evaluation_fixture.json > /dev/null`
- Passed: `git diff --check`

No tests, services, browser automation, NAS access, provider requests, Docker, Portainer, deployment, merge, or push were run.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None. The fixture intentionally declares calibration support as insufficient instead of fabricating a calibrated probability.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Plans 90-02 and 90-03 can consume the frozen vocabulary and manifest to implement eligibility gates and validate fixture-backed resolver replay. The fixture is not an activation decision, production-quality claim, real-library sample, or scale measurement.

## Self-Check: PASSED

- Confirmed both product artifacts exist at their declared paths.
- Confirmed task commits `e3483834f` and `53ac4a22a` exist in Git history.

---
*Phase: 90-za-probabilistische-spielerkennung*
*Completed: 2026-12-28*
