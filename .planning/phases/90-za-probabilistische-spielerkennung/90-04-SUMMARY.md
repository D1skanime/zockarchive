---
phase: 90-za-probabilistische-spielerkennung
plan: "04"
subsystem: metadata-learning-evaluation
tags: [offline-evaluation, calibration, active-learning, privacy]
requires:
  - phase: 90-03
    provides: Frozen resolver replay and four-arm held-out comparison
provides:
  - Disjoint, report-only calibration safety record
  - Bounded privacy-safe review inputs and equal-budget policy comparison contract
affects: [phase90-documentation, phase90-verification]
tech-stack:
  added: []
  patterns: [disjoint-calibration, unavailable-safety-state, report-only-review-input]
key-files:
  created:
    - backend/handler/metadata/learning/phase90_review_inputs.py
  modified:
    - backend/handler/metadata/learning/phase90_evaluator.py
key-decisions:
  - "Calibration maps decision buckets only from the calibration split and reports probability metrics only for supported held-out suggestions."
  - "The frozen fixture is too small for calibration and cross-platform Active Learning claims, so both remain explicitly unavailable."
  - "Review projections retain only codes, buckets, versions and digests, never a queue, raw source context, assignment or probability."
completed: 2026-12-28
---

# Phase 90 Plan 04: Calibration and Review Inputs Summary

**Report-only calibration safety and privacy-safe review diagnostics preserve the frozen reference while correctly withholding unsupported probability and policy claims.**

## Accomplishments

- Added a disjoint calibration path that fits decision-category mappings from the calibration split only and evaluates eligible held-out suggestions only.
- Reports Brier score, reliability bins, coverage and sample count only when declared support thresholds are met. The supplied fixture remains descriptive-only because it has two eligible calibration rows and one eligible held-out row, below the threshold of five for each.
- Preserved predeclared activation budgets as unset and records that the frozen reference remains active pending later human approval.
- Added bounded review diagnostics for compatible-candidate state, rank-separation bucket, conflicts, origin, independence, recurrence digest, diversity bucket, and model/catalog versions.
- Added a non-persistent equal-budget offline comparison design for reasoned priority, deterministic seeded random and uncertainty-only ordering. The supplied fixture reports all three unavailable because it covers two labelled platform strata, below the required three, and preserves its non-queue slice separately.

## Task Commits

1. **Task 1: Report calibration only when its disjoint evidence supports it** - `3507b77b9` (feat)
2. **Task 2: Compare offline equal-budget Active Learning policies and project safe reasons** - `d8b4691ca` (feat)

## Verification

- Passed: `cd backend && uv run python -m compileall handler/metadata/learning/phase90_evaluator.py`
- Passed: `cd backend && uv run python -m compileall handler/metadata/learning/phase90_evaluator.py handler/metadata/learning/phase90_review_inputs.py`
- Passed: `git diff --check -- backend/handler/metadata/learning/phase90_evaluator.py backend/handler/metadata/learning/phase90_review_inputs.py`

No tests or test framework, evaluator execution, browser, NAS access, provider requests, Docker, Portainer, deployment, merge, or push ran.

## Deviations from Plan

None. The fixture support states are intentionally reported as unavailable rather than inferred.

## Known Stubs

None. Unavailable calibration and policy results are intentional evidence boundaries, not placeholders. Phase D remains responsible for a review UI or workflow.

## Next Phase Readiness

Plan 90-05 can document the no-activation, evidence-origin and Root UAT boundaries. This plan creates neither a model activation nor a review queue, endpoint, persisted label, automatic assignment, or UI.

## Self-Check: PASSED

- Confirmed the evaluator and review-input module exist at their declared paths.
- Confirmed task commits `3507b77b9` and `d8b4691ca` exist in Git history.
