---
phase: 90-za-probabilistische-spielerkennung
plan: "05"
subsystem: metadata-learning-documentation
tags: [offline-evaluation, activation-boundary, provenance, active-learning]
requires:
  - phase: 90-04
    provides: Report-only calibration and bounded review-input contract
provides:
  - Current ownership and no-activation architecture boundary
  - Reproducible four-arm evaluation and open-evidence record
affects: [phase90-verification, root-uat-handoff]
tech-stack:
  added: []
  patterns: [fixture-only-evidence, inactive-candidate, protected-conflict-veto]
key-files:
  created:
    - docs/analysis/learning-phase90-evaluation.md
  modified:
    - docs/BACKEND_ARCHITECTURE.md
key-decisions:
  - "The active resolver remains the fail-open reference until declared budgets and later human approval permit activation."
  - "The GB pilot remains a bounded three-title functional observation and is excluded from quality, calibration, throughput and load claims."
  - "Unsupported calibration and Active Learning slices remain unavailable rather than inferred."
completed: 2026-12-28
---

# Phase 90 Plan 05: Evaluation Boundaries Documentation Summary

**Architecture and analysis documentation now distinguish active learning authority from an inactive, fixture-only four-arm candidate comparison.**

## Accomplishments

- Documented personal lifecycle authority, Community provenance projection, personal precedence, conflict vetoes and immediate invalidation of retracted, withdrawn, conflicted or rolled-back evidence.
- Made the frozen resolver reference and no-activation boundary discoverable in backend architecture documentation without introducing a second resolver, endpoint, queue, deployment or UI.
- Added the saved-fixture invocation, immutable four-arm methodology, exact and alias exclusion, held-out metrics, calibration limits and equal-budget Active Learning comparison contract.
- Recorded unavailable evidence honestly, including sparse calibration and policy support, open 100k/500k measurement, and the later Root-owned read-only real-library UAT evidence.
- Preserved the GB pilot as a three-title functional observation after two confirmations, with all three fresh captures OPEN after withdrawal, and excluded it from independent quality, calibration, throughput and load claims.

## Task Commits

1. **Task 1: Record learning authority and activation isolation in architecture** - `353fff725` (docs)
2. **Task 2: Write the frozen four-arm methodology and evidence limits** - `e038d6dbf` (docs)

## Verification

- Passed: `git diff --check -- docs/BACKEND_ARCHITECTURE.md docs/analysis/learning-phase90-evaluation.md`
- Passed: documentation diff review and a no-em-dash check for the new analysis document.

No tests or test framework, evaluator execution, browser, NAS access, provider request, Docker, Portainer, deployment, merge or push ran.

## Deviations from Plan

None. The documentation work executed exactly within the planned offline and non-activating scope.

## Known Stubs

None. Explicit unavailable calibration, Active Learning and Root-owned evidence are evidence boundaries, not placeholders.

## Next Phase Readiness

Plan 90-06 can perform only the planned static verification and assemble the Root Dev UAT handoff. The candidate model remains inactive, and the 100k/500k and real-library evidence remain open.

## Self-Check: PASSED

- Confirmed `docs/BACKEND_ARCHITECTURE.md` and `docs/analysis/learning-phase90-evaluation.md` exist with the documented contracts.
- Confirmed task commits `353fff725` and `e038d6dbf` exist in Git history.
