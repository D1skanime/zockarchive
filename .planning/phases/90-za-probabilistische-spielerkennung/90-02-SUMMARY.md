---
phase: 90-za-probabilistische-spielerkennung
plan: "02"
subsystem: metadata-learning-evaluation
tags: [offline-evaluation, provenance, revocation, conflict-veto]
requires:
  - phase: 90-za-probabilistische-spielerkennung
    provides: Frozen Phase 90 comparison contracts
provides:
  - Pure eligibility for personal and Community offline evidence
  - Deterministic protected-conflict vetoes before ordinal ranking
affects: [phase90-evaluator, phase90-calibration, phase90-active-learning]
tech-stack:
  added: []
  patterns: [pure-policy, provenance-gate, fail-open-conflict-veto]
key-files:
  created:
    - backend/handler/metadata/learning/phase90_evidence.py
  modified: []
key-decisions:
  - "Only explicit replacement counterexamples are admitted as negative labels."
  - "Any protected identity conflict or incomplete candidate set requires OPEN before ranking."
patterns-established:
  - "Offline comparison evidence is admitted only after lifecycle, provenance, version and independence checks."
  - "Community evidence retains personal precedence and does not revive excluded lifecycle states."
requirements-completed: [ZA-SCALE-C-EVIDENCE]
duration: 5min
completed: 2026-12-28
---

# Phase 90 Plan 02: Provenance and Conflict Policy Summary

**Pure offline evidence gates retain revocation provenance, personal authority, and protected identity vetoes before any transfer ranking.**

## Performance

- **Duration:** 5 min
- **Started:** 2026-12-28T16:40:00Z
- **Completed:** 2026-12-28T16:45:34Z
- **Tasks:** 2/2
- **Files modified:** 1

## Accomplishments

- Added pure personal eligibility that accepts active independently identified confirmations and only explicit replacement negatives.
- Added Community admission checks for active approved-version provenance, unique independence keys, conflicts, and local-authority precedence.
- Added a pre-ranking OPEN veto for incomplete or candidate-poor sets and platform, serial, sequel, edition, region, and language conflicts.

## Task Commits

1. **Task 1: Apply lifecycle, provenance and revocation eligibility** - `0f2d31d17` (feat)
2. **Task 2: Enforce protected transfer-conflict vetoes** - `b2d7f95fd` (feat)

## Files Created/Modified

- `backend/handler/metadata/learning/phase90_evidence.py` - Pure immutable-evidence eligibility and transfer veto policy for the offline evaluator.

## Decisions Made

- Kept the policy detached from the live resolver, lifecycle rebuild, projections, and persistence so it cannot activate or revive any evidence.
- Used stable reason codes for provenance, lifecycle, duplicate independence, authority conflicts, candidate completeness, and protected identity boundaries.

## Verification

- Passed: `cd backend && uv run python -m compileall handler/metadata/learning/phase90_evidence.py`
- Passed: `git diff --check -- backend/handler/metadata/learning/phase90_evidence.py`
- The commit hook reported no issues for each changed file.

No tests, services, browser automation, NAS access, provider requests, Docker, Portainer, deployment, merge, or push were run.

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None. This module is intentionally a pure boundary for the following offline evaluator and does not own model activation or scan resolution.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

Plan 90-03 can consume these admissions and veto results while replaying the frozen resolver and evaluating the four arms. The policy does not alter the active model or scanner.

## Self-Check: PASSED

- Confirmed `backend/handler/metadata/learning/phase90_evidence.py` exists.
- Confirmed task commits `0f2d31d17` and `b2d7f95fd` exist in Git history.

---
*Phase: 90-za-probabilistische-spielerkennung*
*Completed: 2026-12-28*
