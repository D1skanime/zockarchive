---
phase: 90-za-probabilistische-spielerkennung
reviewed: 2026-12-28T17:25:54Z
depth: deep
files_reviewed: 12
files_reviewed_list:
  - backend/handler/metadata/learning/__init__.py
  - backend/handler/metadata/learning/phase90_contracts.py
  - backend/handler/metadata/learning/phase90_evaluator.py
  - backend/handler/metadata/learning/phase90_evidence.py
  - backend/handler/metadata/learning/phase90_review_inputs.py
  - backend/handler/metadata/learning/query_variants.py
  - backend/handler/metadata/learning/scan_decision.py
  - backend/tools/phase90_learning_evaluation.py
  - backend/tools/phase90_learning_evaluation_fixture.json
  - docs/BACKEND_ARCHITECTURE.md
  - docs/analysis/learning-phase90-evaluation.md
  - docs/analysis/learning-phase90-root-uat-handoff.md
findings:
  critical: 1
  warning: 2
  info: 0
  total: 3
status: resolved
---

# Phase 90: Code Review Report

**Reviewed:** 2026-12-28T17:25:54Z
**Depth:** deep
**Files Reviewed:** 12
**Status:** issues_found

## Summary

The offline-only and no-activation boundaries are mostly explicit, and no live
service or deployment path was reviewed or exercised. However, the evaluator
does not execute its provenance, revocation, independence, or conflict policy
for any comparison arm. Consequently it can publish a four-arm quality report
whose candidate outcomes and ranking metrics are not derived from the claimed
evidence conditions. The evaluation and architecture documentation currently
overstate that implementation.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: The four-arm result bypasses the declared eligibility and transfer policy

**File:** `backend/handler/metadata/learning/phase90_evaluator.py:168-182,292-343`
**Issue:** `evaluate()` never imports or calls `personal_evidence_eligibility`,
`community_evidence_eligibility`, `admit_*`, or `protected_transfer_veto`.
Instead, all arms reuse the fixture's pre-ranked `candidate_basis` for Top-1,
Top-3 and recall, and `_arm_outcome()` marks every active, conflict-free row as
`suggestion` for both transfer arms. Thus proposed/unresolved origins, stale or
missing provenance, duplicate independence keys, invalid Community generation
and personal-vs-Community conflicts cannot affect the arm. The same ranks are
reported for every arm, so the report cannot measure a transfer difference.
Only the reference arm calls the resolver; the other arm outcomes are
hard-coded labels. This contradicts the claimed independent eligible cohort and
four-arm resolver comparison in `docs/analysis/learning-phase90-evaluation.md:27-57`.
It can turn an ineligible or revoked observation into reported successful
personal/Community transfer, which invalidates the Phase 90 safety and quality
evidence.

**Fix:** Parse each fixture observation into the frozen contract records, admit
personal and Community evidence per arm, apply `protected_transfer_veto` before
ranking, and construct each arm's candidates/outcomes from those admitted
records. Replay the resolver (or a clearly equivalent arm-specific adapter) for
every arm. Derive each metric from that arm-specific result and reject fixture
rows that lack the required provenance, version and lifecycle fields. Update
the documentation only after this behavior is true.

## Warnings

### WR-01: Invalid explicit-counterexample records can wrongly veto Community evidence

**File:** `backend/handler/metadata/learning/phase90_evidence.py:223-239`
**Issue:** `_personal_contradicts()` treats every active
`EXPLICIT_COUNTEREXAMPLE` record as authoritative, but does not require
`personal.is_explicit_negative`. In contrast,
`personal_evidence_eligibility()` only admits that origin when the flag is set.
An invalid or merely proposed-like counterexample can therefore exclude an
otherwise eligible Community record through personal precedence, despite not
being usable personal evidence itself.

**Fix:** Reuse personal eligibility, or at minimum return `False` for
`EXPLICIT_COUNTEREXAMPLE` unless `is_explicit_negative` is true and its
provenance/version checks pass. Pass only admitted personal records into the
Community precedence check.

### WR-02: New evaluator exceeds the repository size limit without a recorded decomposition decision

**File:** `backend/handler/metadata/learning/phase90_evaluator.py:1-718`
**Issue:** This new production module is 718 logical lines. `CLAUDE.md` requires
new production files above 500 lines to have an explicit decomposition review
in the plan or change description. The phase plans do not record one, and the
module combines fixture validation, resolver replay, arm metrics, calibration,
review projections and active-learning policy evaluation. That makes the
critical separation between reference replay and experimental scoring harder to
audit and maintain.

**Fix:** Split the module by stable responsibilities, for example fixture and
manifest validation, resolver replay, metrics/calibration, and review-policy
reporting. If a safe split is genuinely not feasible, add the required explicit
decomposition rationale and follow-up extraction boundary to the phase plan or
change description.

---

_Reviewed: 2026-12-28T17:25:54Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_

## Resolution

- CR-01 resolved: arm scoring now materializes train-only frozen evidence,
  applies personal and Community admissions plus protected-transfer vetoes, and
  derives outcomes and metrics independently for each arm.
- WR-01 resolved: Community precedence considers only personal records that
  satisfy the same personal eligibility policy, including explicit-negative and
  provenance checks.
- WR-02 resolved: immutable arm scoring and report-only Active Learning were
  extracted into focused modules. `phase90_evaluator.py` is below 500 lines.
