---
phase: 90-za-probabilistische-spielerkennung
verified: 2026-12-28T17:45:00Z
status: human_needed
score: 8/8 must-haves verified
overrides_applied: 0
human_verification:
  - test: "Root executes the separately approved, bounded Dev-only UAT on the named read-only selection."
    expected: "The existing quick scan retains provider IDs, confirmation enables only eligible personal evidence, withdrawal does not revive it, protected conflicts remain attributable OPEN or safe suggestions, and conventional fallback remains usable."
    why_human: "This phase intentionally did not access the NAS, call a provider, start a service, or scan a real library."
  - test: "Resolve the pre-existing repository-wide Mypy and root-package build failures, then re-run the approved build gate."
    expected: "The required type/build command is green without suppressing unrelated failures."
    why_human: "The recorded scoped Mypy invocation exited 1 from imported pre-existing errors and uv build exited 2 from root package discovery."
---

# Phase 90: ZA Probabilistische Spielerkennung Verification Report

**Phase Goal:** Evaluate an evidence-aware probabilistic candidate-ranking path against the frozen `LocalLearningRanker` without changing scanner activation, using an identity-safe offline four-arm comparison, revocable provenance, conflict vetoes, calibrated-decision reporting and a Root-owned Dev UAT handoff.

**Verified:** 2026-12-28T17:45:00Z
**Status:** human_needed
**Re-verification:** No, final verification after the committed review repair `6164d6a2c`.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Every arm is pinned to one immutable candidate basis, held-out cohort, seed, catalog generation, model reference and metric definition. | VERIFIED | `phase90_evaluator._validate_manifest()` rejects missing/drifting four-arm fields and split identity leakage; the tool accepts only the reviewed fixture. |
| 2 | The current resolver and deterministic ranker are reproducible reference behavior, while Phase 90 cannot activate or mutate the scanner. | VERIFIED | `replay_reference()` calls `ScanDecisionResolver.resolve()` through fixture-only adapters; `evaluate()` emits `no_activation: true`, and the tool has no persistence or service path. |
| 3 | Confirmed personal corrections transfer, explicit replacements are negatives, unknown alternatives stay unknown, and provenance/revocation are enforced. | VERIFIED | `phase90_evidence.py` gates origin, lifecycle, versions, provenance and independence; `admit_training_evidence()` uses train rows only and only eligible personal records in Community precedence. |
| 4 | Platform, serial, sequel, region/language and edition conflicts prevent unsafe transfer with attributable safe outcomes. | VERIFIED | `_arm_outcome()` calls `protected_transfer_veto()` before experimental ranking and returns `open` with bounded reasons. Invalid explicit counterexamples are rejected before Community precedence. |
| 5 | The identical cohort has distinct reference, no-transfer, personal and personal-plus-verified-Community measures, with exact/alias outside learned-transfer denominators. | VERIFIED | `evaluate_arms()` invokes all four named arms; `_arm_metrics()` emits sample count, Top-1/3, precision, wrong assignments, coverage and exact/alias exclusions. |
| 6 | Uncalibrated ordinal ranks are never probabilities and thin calibration evidence is unavailable rather than inferred. | VERIFIED | `_calibration_report()` requires disjoint support before Brier/reliability/coverage; unsupported output has `probabilities_reported: false`. |
| 7 | Active Learning is a report-only, privacy-safe preparation with equal-budget policies and no queue, label or automatic assignment. | VERIFIED | `phase90_active_learning.py` declares three policies, common budget, effort/quality fields and non-queue slice; `review_input_report()` declares no queue, assignment or probability. |
| 8 | Limits are documented and Root receives a bounded Dev-only handoff without a claimed NAS/provider/scale result. | VERIFIED | The evaluation contract and Root handoff state frozen conditions, GB-pilot limits, stop rules, privacy boundary and open evidence. |

**Score:** 8/8 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `phase90_contracts.py` and the fixture | Immutable offline experiment contract | VERIFIED | Frozen identity, lifecycle, origin and review boundaries are parsed before evaluation. |
| `phase90_evidence.py` | Eligibility, revocation, precedence and conflict policy | VERIFIED | 261-line pure policy, no lifecycle mutation. |
| `phase90_evaluator.py` | Resolver replay, manifest validation and calibration report | VERIFIED | 492 lines and imports extracted arm/Active Learning modules. |
| `phase90_arm_evaluation.py` | Train-only admission and arm metrics | VERIFIED | 304-line module wired into `evaluate()` after the review repair. |
| `phase90_active_learning.py` | Report-only policy/review projection | VERIFIED | 200-line module, no persistence, queue or assignment API. |
| `phase90_review_inputs.py` | Bounded review-input contract | VERIFIED | Used only by the report-only Active Learning projection. |
| `phase90_learning_evaluation.py` | TMPDIR-only fixture runner | VERIFIED | Fixed fixture path, disposable output, no configuration/service/game-file path. |
| Evaluation contract and Root handoff | Evidence limits and UAT procedure | VERIFIED | Both documents match the current no-activation/offline code boundary. |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| Fixture | contracts | manifest/row parsing | WIRED | Manifest validation and `FrozenEvidenceRecord` conversion reject missing required fields. |
| Evaluator | `ScanDecisionResolver` | `replay_reference()` | WIRED | Each held-out row calls `resolve()` and validates frozen level, target, candidate count and reasons. |
| Evaluator | arm evaluation | `admit_training_evidence()` and `evaluate_arms()` | WIRED | Admissions and arm outcomes populate the final report. |
| Arm evaluation | evidence policy | admission functions and veto | WIRED | Experimental outcomes depend on admitted evidence and protected-conflict veto before ordinal targets remain. |
| Tool | evaluator | `evaluate()` | WIRED | Only the reviewed fixture is loaded and serialized under caller `TMPDIR`. |

### Data-Flow Trace

| Artifact | Data | Source | Status |
| --- | --- | --- | --- |
| Evaluator | replays, evidence, arms | Validated synthetic fixture, actual resolver replay, train-only admission | FLOWING within the intentionally offline experiment. |
| Arm evaluation | `AdmittedEvidence`, outcomes | Train rows through eligibility, held-out rows through veto/candidate ordering | FLOWING, arm-specific rather than hard-coded transfer labels. |
| Active Learning | policies/review inputs | Bounded fixture rows | FLOWING, with an explicit unavailable result below support threshold. |

### Review-Fix Verification

`90-REVIEW.md` reported CR-01, WR-01 and WR-02. The committed repair `6164d6a2c` has code evidence:

| Finding | Final code evidence | Status |
| --- | --- | --- |
| CR-01, arms bypass policy | Train-only evidence is admitted, every experimental outcome invokes the veto, and metrics consume resulting arm outcomes. | VERIFIED |
| WR-01, invalid negative could veto Community evidence | `_personal_contradicts()` calls `personal_evidence_eligibility()` before using personal authority. | VERIFIED |
| WR-02, oversized evaluator | Replay/calibration stays in the 492-line evaluator; arm scoring and Active Learning are extracted to 304 and 200 lines. | VERIFIED |

### Behavioral Spot-Checks

No command was re-run by this final verifier. The task prohibits new tests, browser/NAS/provider/Docker activity and this final check is static-only. Existing records report one bounded fixture invocation after the Phase 90 work and after the review repair. This is saved offline evidence, not independent real-library proof.

| Behavior | Existing evidence | Status |
| --- | --- | --- |
| Fixture runner emits four-arm offline report | `90-03-SUMMARY.md`, review-fix SUMMARY | Recorded, not re-executed |
| Scoped Trunk check | `90-06-SUMMARY.md`, previous verification | Recorded pass |
| Mypy and package build | Previous verification records Mypy exit 1 and `uv build` exit 2 | OPEN, not represented as a pass |

### Requirements Coverage

`REQUIREMENTS.md` has no independently machine-mappable Phase 90 rows. The Roadmap IDs are covered by plan frontmatter and code/documentation evidence.

| Requirement | Plans | Status | Evidence |
| --- | --- | --- | --- |
| ZA-SCALE-C-REFERENCE | 90-01, 90-03 | SATISFIED | Frozen manifest and resolver replay. |
| ZA-SCALE-C-EVIDENCE | 90-02 | SATISFIED | Admission, revocation and precedence policy. |
| ZA-SCALE-C-EVALUATION | 90-01, 90-03 | SATISFIED | Four arms with exact/alias separation. |
| ZA-SCALE-C-CALIBRATION | 90-04 | SATISFIED | Disjoint report path, safely unavailable below support. |
| ZA-SCALE-C-ACTIVE-LEARNING | 90-04 | SATISFIED | Equal-budget report-only policy contract. |
| ZA-SCALE-C-DOCS | 90-05 | SATISFIED | Architecture and analysis documentation. |
| ZA-SCALE-C-UAT | 90-06 | SATISFIED | Root-owned non-authorizing Dev-only handoff. |

### GSD Artifact Completeness

`90-CONTEXT.md`, all six wave-annotated plans, all six summaries, `90-REVIEW.md`, the review-fix quick PLAN/SUMMARY and this report exist. The Roadmap records 6/6 plans complete. Root UAT and scale evidence are deliberately open evidence, not missing phase artifacts.

### Anti-Patterns Found

No Phase 90 debt marker, placeholder handler, automatic activation path or final production module above the 500-line decomposition review threshold was found. The three review findings have the concrete post-fix evidence listed above.

### Human Verification Required

#### 1. Root bounded Dev-only UAT

**Test:** Follow `docs/analysis/learning-phase90-root-uat-handoff.md` only after separate approval, using its named read-only selection and stop rules.

**Expected:** Provider-ID persistence, confirmation, withdrawal, conflict-veto and fallback observations are captured without expanded selection or provider retry.

**Why human:** This phase deliberately did not access private game sources, providers or a running Dev stack.

#### 2. Repository build/type gate

**Test:** Resolve the recorded pre-existing Mypy import graph and root package discovery failures outside this phase, then run the approved build/type gate.

**Expected:** A green gate, or an explicit repository-level disposition that does not misrepresent failed commands as Phase 90 evidence.

**Why human:** The requested pre-UAT type/build proof is not green in the existing record, though scoped Trunk passed and no Phase 90 target-file Mypy error was recorded.

## Open Evidence Boundary

- Root's separately approved limited Dev-only UAT, with no scan/provider action started by this phase.
- Any real NAS/provider observation and the 100,000/500,000 measurements.
- Calibration and Active Learning quality claims on sufficiently independent, adequately sized evidence.
- A repository-wide green Mypy and package build.

The GB pilot remains only the documented three-title functional observation after two confirmations, followed by OPEN outcomes after withdrawal. It is not independent model-quality, calibration, provider-throughput or load proof.

---

_Verified: 2026-12-28T17:45:00Z_
_Verifier: the agent (gsd-verifier)_
