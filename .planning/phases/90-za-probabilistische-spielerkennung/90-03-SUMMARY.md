---
phase: 90-za-probabilistische-spielerkennung
plan: "03"
subsystem: metadata-learning-evaluation
tags: [offline-evaluation, resolver-replay, four-arm-comparison, fixture]
requires:
  - phase: 90-za-probabilistische-spielerkennung
    provides: Frozen comparison contracts and eligibility gates
provides:
  - Strict fixture-backed ScanDecisionResolver replay
  - Comparable four-arm metrics with excluded exact and alias strata
  - TMPDIR-only privacy-safe evaluation evidence
affects: [phase90-calibration, phase90-active-learning, phase90-documentation]
tech-stack:
  added: []
  patterns: [dependency-injected-resolver-replay, offline-fixture-boundary]
key-files:
  created:
    - backend/handler/metadata/learning/phase90_evaluator.py
    - backend/tools/phase90_learning_evaluation.py
  modified:
    - backend/tools/phase90_learning_evaluation_fixture.json
    - backend/handler/metadata/learning/scan_decision.py
key-decisions:
  - "Resolver results are replayed against in-memory adapters and checked before metrics aggregate."
  - "Raw candidate ranks remain ordinal diagnostics and never become probabilities or an activation decision."
patterns-established:
  - "Pure offline resolver use injects merger and query-variant dependencies instead of loading live state."
  - "Exact catalog and alias strata remain visible but outside learned-transfer denominators."
requirements-completed: [ZA-SCALE-C-REFERENCE, ZA-SCALE-C-EVALUATION]
duration: 33min
completed: 2026-12-28
---

# Phase 90 Plan 03: Offline Four-Arm Evaluation Summary

**Fixture-backed resolver replay validates exact, suggestion, and OPEN decisions before reporting four comparable, non-activating learning arms.**

## Performance

- **Duration:** 33 min
- **Completed:** 2026-12-28
- **Tasks:** 2/2
- **Files modified:** 6

## Accomplishments

- Replayed every held-out input through `ScanDecisionResolver.resolve()` with an in-memory repository and Community snapshot, rejecting mismatched level, target, candidate count, or reason codes.
- Reported reference, no-transfer, personal, and personal-plus-verified-Community metrics on the identical frozen cohort, with candidate recall, Top-1, Top-3, precision, wrong assignments, coverage, and decision outcomes.
- Kept exact catalog and alias cases in separate strata and retained ordinal rank diagnostics without treating ranks as probabilities.
- Added a fixture-only runner that writes one privacy-safe report below `TMPDIR`; it accepts no arbitrary fixture, activation, provider, browser, database, NAS, Docker, or Portainer path.

## Task Commits

1. **Task 1: Replay the frozen resolver and implement the comparable four-arm evaluator** - `f20239efd` (feat)
2. **Task 2: Add a TMPDIR-only fixture runner and bounded offline evidence command** - `3e2dd3b9b` (feat)

## Files Created/Modified

- `backend/handler/metadata/learning/phase90_evaluator.py` - Strict resolver replay and four-arm aggregation.
- `backend/tools/phase90_learning_evaluation.py` - Reviewed-fixture-only TMPDIR report command.
- `backend/tools/phase90_learning_evaluation_fixture.json` - Corrected synthetic independent-candidate basis for the actual suggestion contract.
- `backend/handler/metadata/learning/scan_decision.py` - Dependency injection seam retaining the active resolver behavior while enabling no-I/O replay.
- `backend/handler/metadata/learning/query_variants.py` - Defers live Community imports until a live resolver needs them.

## Decisions Made

- The actual resolver remains the reference decision boundary. Fixture adapters replace only repository and Community I/O, and the replay suppresses provider query variants because they do not affect the resolver outcome.
- The report has `no_activation: true`; no evaluator code persists state, rebuilds lifecycle projections, or modifies scan integration.

## Verification

- Passed: `cd backend && PYTHONPYCACHEPREFIX=<TMPDIR>/pycache uv run python -m compileall handler/metadata/learning/query_variants.py handler/metadata/learning/scan_decision.py handler/metadata/learning/phase90_evaluator.py tools/phase90_learning_evaluation.py`
- Passed: one bounded direct fixture invocation to a disposable `TMPDIR` directory, reporting `{"dataset_version": "phase90-fixture-v1", "arms": 4}`.
- Passed: `git diff --check` before both task commits.

No tests or test framework, browser, live service, provider, database, NAS, Docker, Portainer, deployment, merge, or push ran. The disposable output and Python bytecode directory were removed after each invocation.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Corrected the frozen suggestion fixture for the resolver's real independent-evidence contract**
- **Found during:** Task 1
- **Issue:** A suggestion with two fixture candidates cannot satisfy both the resolver's two-independent-evidence leader requirement and its required competing candidate.
- **Fix:** Added a second independent evidence row for the winning synthetic target, retained a separate competitor, and corrected the frozen bounded count to three.
- **Files modified:** `backend/tools/phase90_learning_evaluation_fixture.json`
- **Verification:** Strict replay accepted the expected suggestion only after the corrected three-row fixture was used.
- **Committed in:** `f20239efd`

**2. [Rule 3 - Blocking] Made resolver imports and collaborators defer live-state dependencies**
- **Found during:** Task 1
- **Issue:** Eager package, Community, and database imports made a pure fixture command require runtime configuration before it could instantiate the current resolver.
- **Fix:** Deferred database-backed exports and Community provider imports, then injected fixture-only merger and variant collaborators into the resolver replay.
- **Files modified:** `backend/handler/metadata/learning/__init__.py`, `backend/handler/metadata/learning/query_variants.py`, `backend/handler/metadata/learning/scan_decision.py`
- **Verification:** The direct runner completed without runtime configuration or service access.
- **Committed in:** `f20239efd`

**Total deviations:** 2 auto-fixed, one resolver-contract correction and one offline-execution blocker.
**Impact on plan:** Both changes are limited to making the planned strict, no-I/O replay truthful and executable. The active resolver still defaults to its existing live collaborators.

## Known Stubs

None. Calibration and activation remain intentionally owned by later plans.

## User Setup Required

None. The tool requires only a caller-supplied disposable `TMPDIR` output directory.

## Next Phase Readiness

Plan 90-04 can add report-only calibration safety and review inputs using the frozen four-arm outcome report. This result is a small synthetic executable observation, not a real-library quality, calibration, load, or activation claim.

## Self-Check: PASSED

- Confirmed both product artifacts and the corrected frozen fixture exist.
- Confirmed task commits `f20239efd` and `3e2dd3b9b` exist in Git history.

---
*Phase: 90-za-probabilistische-spielerkennung*
*Completed: 2026-12-28*
