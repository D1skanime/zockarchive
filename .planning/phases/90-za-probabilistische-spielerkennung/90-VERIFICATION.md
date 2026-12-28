# Phase 90 verification, probabilistic game identification

**Verified:** 2026-12-28
**Scope:** Pre-UAT static and offline evidence only
**Verdict:** The Phase 90 candidate path remains inactive and its bounded
offline evidence is complete. Scoped Trunk passes. The requested Mypy and
package-build commands have recorded, pre-existing repository-wide failures,
so they are not green evidence for the phase and remain open outside this
plan's changed files.

## Goal-backward evidence

| Phase 90 requirement | Implemented evidence | Verification status |
| --- | --- | --- |
| Frozen reference | `LocalLearningRanker` and `ScanDecisionResolver` are replayed through the saved synthetic fixture. `90-03-SUMMARY.md` records the completed no-I/O resolver replay. | Completed offline evidence. The active scanner/reference was not changed. |
| Provenance, revocation and conflicts | `phase90_evidence.py` admits independently confirmed personal evidence, treats explicit replacement records as negatives, and vetoes protected platform, serial, sequel, region/language and edition conflicts. `90-02-SUMMARY.md` records the result. | Completed offline implementation evidence. |
| Four-arm comparison | `learning-phase90-evaluation.md` documents identical frozen candidate, catalog, model, seed and held-out conditions for reference, no transfer, personal, and personal plus verified Community transfer. It separates exact-catalog and alias strata from learned transfer metrics. | Completed fixture-only evidence. Rank ordering diagnostics are separate from calibration and never probabilities. |
| Calibration | `90-04-SUMMARY.md` records a disjoint report-only calibration path. The frozen fixture is below the stated support threshold, therefore Brier, reliability, coverage and sample-size claims remain unavailable. | Correctly unavailable, no inferred probability claim. |
| Active Learning | `phase90_review_inputs.py` and the analysis contract define equal-budget prioritized, seeded-random and uncertainty-only comparisons, effort per proposed and confirmed case, independent quality, and a representative non-queue slice. | All three policy results, effort measures and non-queue sample result are unavailable for the fixture because it has only two labelled platform strata, below the three-stratum minimum. No queue or UI was created. |
| Documentation and Root UAT | `learning-phase90-evaluation.md` records the frozen comparison and open evidence. `learning-phase90-root-uat-handoff.md` defines a Root-owned, Dev-only limited procedure, read-only sources, persisted provider-ID observation, confirmation, withdrawal, unsafe-case checks and stop conditions. | Completed documentation and handoff. The handoff does not authorize or execute a scan. |

## Executed technical checks

| Command | Outcome | Interpretation |
| --- | --- | --- |
| `uv run mypy backend/handler/metadata/learning/phase90_contracts.py backend/handler/metadata/learning/phase90_evidence.py backend/handler/metadata/learning/phase90_evaluator.py backend/handler/metadata/learning/phase90_review_inputs.py` | Exit 1, `Found 146 errors in 49 files`. The final log has no error line in any of the four Phase 90 target files. | Not green because Mypy follows imports into pre-existing unrelated failures. Phase 90 local type findings discovered during this run were corrected. |
| `trunk check backend/handler/metadata/learning/phase90_contracts.py backend/handler/metadata/learning/phase90_evidence.py backend/handler/metadata/learning/phase90_evaluator.py backend/handler/metadata/learning/phase90_review_inputs.py backend/tools/phase90_learning_evaluation.py` | Exit 0, `Checked 5 files`, `No issues`. | Passed scoped lint. |
| `uv build` | Exit 2. The root package build stops at existing automatic discovery of multiple top-level packages. A `backend`-directory invocation also cannot run because that directory has no package manifest. | Open repository packaging configuration issue, not a Phase 90 package artifact or a passing production build. |
| `git diff --check` | Exit 0. | Passed whitespace validation. |

No test framework, test suite, browser automation, NAS access, provider call,
Docker or Portainer action, deployment, migration, merge, or push was run.
No direct fixture replay was repeated here because the completed, saved-fixture
evidence is already recorded in `90-03-SUMMARY.md` and no rerun was needed to
verify this final documentation and static-check task.

## Candidate activation and fallback

The candidate evaluator does not persist state, rebuild evidence, mutate the
scanner, or activate a model. The existing exact, suggestion and OPEN decision
path remains the reference. Candidate-poor, unconfirmed, withdrawn and
protected-conflict cases remain attributable OPEN or safe suggestions, with
conventional detection still available.

## Open evidence, owned by Root

- A separately approved, named and limited Dev-only UAT on read-only source
  folders, including independent new titles, persisted provider-ID observation,
  confirmation, withdrawal, protected conflicts and attributable unsafe-case
  outcomes.
- Any real NAS scan or provider interaction. An unexpected provider error,
  refusal or rate limit stops the later Root procedure immediately with no retry
  loop or expanded selection.
- The 100,000 and 500,000 measurements. They were not started and no small
  measurement is a load substitute.
- A supported calibration or Active Learning quality claim on sufficiently
  independent, adequately sized evidence.
- A green repository-wide Mypy and package-build result, which cannot be
  represented by the scoped Trunk pass.

## GB pilot boundary

The GB pilot remains the fixed three-title functional observation only: after
two confirmations, normal quick scan found three previously unknown titles via
real LaunchBox catalog entries and persisted correct IDs. After withdrawal, a
fresh capture left all three OPEN. It is not an independent quality,
calibration, provider, throughput or load result for the candidate model.
