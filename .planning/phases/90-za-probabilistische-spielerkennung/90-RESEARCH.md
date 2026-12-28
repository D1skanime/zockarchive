# Phase 90: ZA Probabilistic Game Recognition - Research

**Researched:** 2026-12-28
**Domain:** Evidence-aware, offline candidate ranking and comparable evaluation
**Confidence:** HIGH for the present architecture and safety boundaries, MEDIUM for quality claims because real-library evidence is deliberately deferred.

## User Constraints (from CONTEXT.md)

### Locked Decisions

- Freeze the current `LocalLearningRanker`, `ScanDecisionResolver` decision semantics and frozen candidate inputs as an explicit reproducible reference.
- Use one immutable held-out cohort, candidate basis, seed, catalog generation, model version and metric definitions for every comparison condition.
- Report reference, no-transfer, personal-transfer, and personal-plus-verified-community-transfer separately. Do not promote a candidate model automatically.
- Report exact catalog and alias matches separately from learned transfer. Do not let an exact repeat claim a transfer improvement.
- Only independently confirmed local corrections are personal training labels. Explicit counterexamples are negative labels, while proposed or unresolved alternatives remain unknown.
- Preserve platform, provider, source, game identity, edition family, generation, independence key, model version and lifecycle status at every training/evaluation boundary.
- Use Community evidence only when the active approved generation, provenance, independence and non-conflict rules already make it eligible. Personal corrections retain precedence.
- A local retraction, Community withdrawal, conflict or rollback immediately excludes its derived evidence. Reversion cannot revive invalid evidence.
- Serial, platform, sequel, region/language and edition conflicts veto semantic similarity and transfer rather than being outweighed by it.
- The existing exact/suggestion/OPEN fallback stays available. Candidate-poor, unknown and unsafe cases stay OPEN or a suggestion with attributable reason.
- Rank values are never probabilities. Only a separately calibrated decision may report probability, with Brier score, reliability bins, coverage and sample size. Thin evidence receives descriptive safety levels.
- Produce durable, privacy-safe review-ready reasons and priority inputs, not a new user-facing queue. Phase D owns the UI and operator workflow.
- Publish Top-1, Top-3, precision, wrong-assignment rate, automatic coverage, open/suggestion outcomes and sample counts for the independent cohort, with exact/alias exclusions stated beside transfer metrics.
- Calibration belongs to its disjoint calibration slice and is evaluated on the held-out cohort. The reference remains active unless predeclared quality, error-risk and calibration budgets are met and human approval later permits activation.
- Document a Dev-only Root UAT procedure with a named, limited, read-only NAS selection, independent new titles, protected source folders, persisted provider IDs, confirmation, withdrawal and unsafe-case checks. It is preparation only, not authorization to scan the NAS in this phase.
- Reuse the GB pilot statement precisely: three unknown titles were found after two confirmations by normal quick scan from real LaunchBox entries and IDs persisted; after withdrawal, a fresh capture left all three OPEN.

### the agent's Discretion

- Choose the smallest coherent modules, schemas and offline fixture extensions that meet these constraints. Do not introduce a heavyweight ML dependency or semantic model unless the frozen evidence demonstrates a bounded need.

### Deferred Ideas (OUT OF SCOPE)

- Intelligence Center and Active Learning user interfaces, bulk selection and review operations belong to Phase D.
- Community editorial workflows belong to Phase E.
- 100,000/500,000 and multi-million scale measurements remain Root-owned open evidence, and are not run in this phase.

## Project Constraints (from AGENTS.md and CLAUDE.md)

- Work only in the canonical Linux checkout and preserve unrelated work. [VERIFIED: `AGENTS.md`, `CLAUDE.md`]
- New documentation and code comments are English, do not use em dashes, and implementation documentation must describe the responsible domain contract rather than phase history. [VERIFIED: `CLAUDE.md`]
- New production modules target 500 logical lines or less, and new behavior needs architecture documentation in the same change. [VERIFIED: `CLAUDE.md`]
- No tests or test-suite runs may be added or run before Root Live UAT. Pre-UAT technical evidence is typecheck, lint, and build only. [VERIFIED: job instructions, `90-CONTEXT.md`]
- This phase must not run browser automation, NAS scans, provider requests, Docker or Portainer actions, deployment, merge, or push. [VERIFIED: job instructions, `90-CONTEXT.md`]
- No secret, private path, ROM content, credentials, provider payload, or resolved environment value may enter Git or generated evidence. [VERIFIED: job instructions, `CLAUDE.md`]

## Summary

`ScanDecisionResolver` is the sole learning decision boundary. It reads a versioned, bounded personal projection plus active Community snapshots, returns only exact, suggestion, or OPEN, and lets ordinary provider detection continue after OPEN. `LocalLearningRanker` is a deterministic ordering model, not a calibrated classifier. [VERIFIED: `backend/handler/metadata/learning/scan_decision.py`, `backend/handler/metadata/learning/ranker.py`, `docs/BACKEND_ARCHITECTURE.md`]

Phase 90 should extend the Phase 88 offline fixture contract, not replace scanner behavior. One immutable manifest must freeze candidate basis, reference model, catalog generation, seed, identities/families and metric semantics, then score the same held-out cohort in four named arms. Personal and Community arms may consume only eligible, independent, non-conflicting active evidence. [VERIFIED: `90-CONTEXT.md`, `backend/tools/phase88_learning_evaluation.py`, `backend/handler/metadata/learning/evidence_merge.py`]

**Primary recommendation:** build a pure, audit-friendly comparison module and versioned fixture extension around the current ranker. Keep runtime activation on the frozen reference until later human approval and declared gates are met. [VERIFIED: `90-CONTEXT.md`]

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
| --- | --- | --- | --- |
| Frozen four-arm experiment and metric report | API / Backend | Database / Storage | A developer tool consumes reviewed fixture records and emits disposable output without changing scanner state. [VERIFIED: `backend/tools/phase88_learning_evaluation.py`] |
| Personal evidence and negative labels | API / Backend | Database / Storage | The lifecycle owns active confirmations/retractions and derives ranker examples. [VERIFIED: `backend/handler/metadata/learning/evidence_lifecycle.py`] |
| Community provenance and withdrawal eligibility | API / Backend | Database / Storage | The merger consumes active catalog projections, preserves tokens, and filters contradicting entries. [VERIFIED: `backend/handler/metadata/learning/evidence_merge.py`, `docs/METADATA_CATALOG.md`] |
| Conflict vetoes and OPEN fallback | API / Backend | Database / Storage | Feature extraction and resolver ranking apply protected-context conflicts before suggestion. [VERIFIED: `backend/handler/metadata/learning/features.py`, `backend/handler/metadata/learning/scan_decision.py`] |
| Calibration and safety-level report | API / Backend | Browser / Client | Phase 90 calculates report-only metrics. Phase D later owns presentation. [VERIFIED: `90-CONTEXT.md`] |
| Root UAT handoff | API / Backend | Operations | Documentation identifies a later Dev-only read-only process without invoking a scan. [VERIFIED: `90-CONTEXT.md`, `docs/analysis/learning-phase89-uat-handoff.md`] |

## Standard Stack

| Component | Purpose | Why it is standard here |
| --- | --- | --- |
| Existing Python standard-library evaluator | Fixture validation, deterministic comparisons, JSON reports, simple calibration arithmetic | Phase 88 already controls `TMPDIR` output without application configuration or services. [VERIFIED: `backend/tools/phase88_learning_evaluation.py`] |
| `LocalLearningRanker` `local-profile-v4` | Frozen reference and compatible personal-transfer arm | It is the present deterministic ranker with explicit positive and replacement-negative behavior. [VERIFIED: `backend/handler/metadata/learning/ranker.py`] |
| Existing feature and resolver contracts | Protected context, bounded candidates, reasons, exact/suggestion/OPEN semantics | They separate rank ordering from probabilities. [VERIFIED: `backend/handler/metadata/learning/features.py`, `backend/handler/metadata/learning/scan_decision_models.py`] |
| Phase 88 fixture/evaluator | Versioning, split validation, exact exclusion, baseline metric schema | Extend this instead of creating a parallel format. [VERIFIED: `backend/tools/phase88_learning_evaluation.py`, `backend/tools/phase88_learning_evaluation_fixture.json`] |
| Lifecycle and merger | Personal authority and Community eligibility | Reuse them as sources of truth, not duplicate stores. [VERIFIED: `backend/handler/metadata/learning/evidence_lifecycle.py`, `backend/handler/metadata/learning/evidence_merge.py`] |

**Installation:** No package installation is recommended. [VERIFIED: `90-CONTEXT.md`, repository inspection]

## Package Legitimacy Audit

No external package is planned, so no package legitimacy audit is needed. [VERIFIED: `90-CONTEXT.md`]

## Architecture Patterns

### System Architecture Diagram

```text
reviewed Phase 90 fixture
  | versions, identity/family, candidates, provenance
  v
fixture validation and split guard
  |--> reject leakage or ineligible labels
  v
frozen candidate cohort -----------------------------------------------+
  |                                                                    |
  +--> reference ranker                                                |
  +--> no-transfer comparator                                          |
  +--> personal eligible evidence                                      |
  +--> personal plus eligible Community evidence                       |
          |                                                            |
          +--> protected conflict gate --> OPEN/reason                 |
          +--> ordering only, no scanner activation                   |
                                                                       v
calibration slice --> mapping --> held-out Brier/reliability/coverage report
                                                                       |
                                                                       v
four-arm metrics + privacy-safe review inputs --> TMPDIR --> Root UAT handoff
```

### Pattern 1: Immutable arm specification

Use one data-only manifest containing cohort version, candidate revision, seed, catalog generation, reference-model fingerprint, arm name and metric definitions. Derive every arm from that manifest and reject comparisons with mismatched values. [VERIFIED: `90-CONTEXT.md`, `backend/tools/phase88_learning_evaluation.py`]

### Pattern 2: Eligibility before learning

Admit evidence only after checking origin, active lifecycle status, platform, provider-qualified target, game identity, edition family, independence key, source context and version linkage. Admit a false label only when an explicit replacement supplies rejected target/features. Proposed, unresolved, automatic, or unselected alternatives stay unknown. [VERIFIED: `90-CONTEXT.md`, `backend/handler/metadata/learning/evidence_lifecycle.py`]

### Pattern 3: Hard conflict gate before similarity

Run platform, serial, sequel, edition, region and language checks before score ordering. Multilingual or semantic similarity is a bounded feature only after protected checks pass. A gate failure remains OPEN or a reviewable suggestion reason. [VERIFIED: `90-CONTEXT.md`, `backend/handler/metadata/learning/features.py`, `backend/handler/metadata/learning/scan_decision.py`]

### Pattern 4: Calibrate a decision, not a rank

Fit any mapping only on the disjoint calibration slice and assess Brier score, reliability bins, coverage and sample count only on held-out cases. Do not emit probabilities for exact links, truncated/incomplete candidate sets, OPEN cases, or strata below a declared minimum. [VERIFIED: `90-CONTEXT.md`, `backend/handler/metadata/learning/scan_decision.py`]

### Pattern 5: Review-ready reasons without a queue

Preserve bounded reason codes, candidate count, rank separation, conflict flags, origin category, model/catalog versions and a priority-input tuple. Do not retain source names, paths, raw provider data or personal identifiers in committed reports. Phase D owns the queue. [VERIFIED: `90-CONTEXT.md`, `backend/handler/metadata/learning/scan_decision_models.py`]

### Anti-Patterns to Avoid

- Treating unchosen candidates as negatives. The lifecycle permits only a consciously replaced target as explicit negative evidence. [VERIFIED: `backend/handler/metadata/learning/evidence_lifecycle.py`]
- Counting package copies as independent Community evidence. Deduplicate by upstream independence key. [VERIFIED: `docs/METADATA_CATALOG.md`, `backend/handler/metadata/learning/evidence_merge.py`]
- Treating exact links or aliases as transfer. Exclude them from transfer denominators. [VERIFIED: `90-CONTEXT.md`, `backend/tools/phase88_learning_evaluation.py`]
- Promoting an offline winner to active scanner behavior. This phase has no activation. [VERIFIED: `90-CONTEXT.md`]
- Representing an ordinal rank as probability. [VERIFIED: `backend/handler/metadata/learning/ranker.py`, `backend/handler/metadata/learning/scan_decision_models.py`]

## Don't Hand-Roll

| Problem | Do not build | Use instead | Why |
| --- | --- | --- | --- |
| Candidate acquisition | Provider client or bulk crawler | Existing frozen candidate inputs and provider-qualified scan path | The comparison needs reproducibility and may not call providers. [VERIFIED: `90-CONTEXT.md`, `scan_decision.py`] |
| Learning lifecycle | Parallel evidence table or separate model state | `LearningEvidenceLifecycle` and its projections | This preserves correction/retraction authority. [VERIFIED: `evidence_lifecycle.py`] |
| Community trust model | New publisher/contributor flow | Existing active-generation provenance, conflict, retraction and independence contract | Community evidence is read-only and generation-qualified. [VERIFIED: `docs/METADATA_CATALOG.md`, `evidence_merge.py`] |
| Review UI | New endpoint or queue surface | Reason and priority inputs only | Phase D owns it. [VERIFIED: `90-CONTEXT.md`] |
| Heavy ML framework | Semantic-model dependency | Current ranker plus bounded fixture-only experiment | No demonstrated need exists, and evidence is sparse/revocable. [VERIFIED: `90-CONTEXT.md`, `ranker.py`] |

## Evaluation Contract

### Four comparable arms

| Arm | Permitted evidence | Required output | Prohibited conclusion |
| --- | --- | --- | --- |
| Frozen reference | Frozen current ranker state and frozen candidates | Baseline Top-1/Top-3, precision, coverage, wrong assignments, open/suggestion counts | Not a probability or activation approval. [VERIFIED: `90-CONTEXT.md`, `ranker.py`] |
| No transfer | Frozen candidates with learned transfer disabled | Same denominator and metrics | Cannot borrow aliases, exact links, personal or Community evidence. [VERIFIED: `90-CONTEXT.md`] |
| Personal transfer | Independently confirmed active local corrections plus explicit correction negatives | Same metrics, origin/eligibility counts, exact/alias exclusions | Proposed, automatic, duplicate, revoked, unresolved data is not training evidence. [VERIFIED: `90-CONTEXT.md`, `evidence_lifecycle.py`] |
| Personal plus verified Community | Personal arm plus eligible active approved Community facts | Same metrics, provenance/independence/conflict counts and attribution | Cannot override personal authority or revive withdrawn/rolled-back evidence. [VERIFIED: `90-CONTEXT.md`, `evidence_merge.py`, `METADATA_CATALOG.md`] |

All arms share immutable cohort, candidate revision, seed, catalog generation, provider namespace and candidate limits. Exact catalog and alias rows are separate groups, and transfer metrics state their exclusions in the same report. [VERIFIED: `90-CONTEXT.md`, `backend/tools/phase88_learning_evaluation.py`]

### Metric semantics

| Metric | Contract |
| --- | --- |
| Candidate recall | Target present in the frozen candidate set divided by held-out eligible labels. It is unavailable if candidate basis differs. [VERIFIED: `backend/tools/phase88_learning_evaluation.py`] |
| Top-1 / Top-3 | Correct leader, or target among first three, on the same held-out denominator. Include count and supported uncertainty interval. [VERIFIED: `backend/tools/phase88_learning_evaluation.py`] |
| Precision / wrong assignment | Correct suggestions divided by all suggestions, and incorrect suggestions as a count. Do not turn OPEN/exact/missing candidates into implicit false positives. [VERIFIED: `90-CONTEXT.md`] |
| Automatic coverage | Count decisions by exact/suggestion/OPEN separately and retain the denominator. [VERIFIED: `90-CONTEXT.md`, `scan_decision_models.py`] |
| Calibration | Held-out outcomes of a calibration-fitted mapping, including Brier score, reliability bins, coverage and sample count only where supported. [VERIFIED: `90-CONTEXT.md`] |

### Active Learning preparation

Persist only review inputs, not an active queue: uncertainty between compatible candidates, rank separation, candidate-cap/missing-candidate state, novelty or recurrence key, conflict type, evidence origin/independence, and diversity bucket. Priority is review ordering, never assignment probability. Candidate-free cases remain separately identifiable so they do not dominate merely for being uncertain. [VERIFIED: `90-CONTEXT.md`, `backend/handler/metadata/learning/scan_decision.py`]

## Common Pitfalls

### Leakage turns transfer into memorization

Do not allow title, sequel, edition, alias, or copied Community facts across train/calibration/held-out rows. Enforce game identity, edition-family, source/provider and Community independence keys as disjoint partitions. [VERIFIED: `90-CONTEXT.md`, `backend/tools/phase88_learning_evaluation.py`]

### Revoked evidence survives in a fitted artifact

Include lifecycle status, local derived-state version, Community generation/projection/validity token and model fingerprint in every arm manifest. Reject any arm containing retracted, conflicted, rolled-back or mismatched evidence. [VERIFIED: `90-CONTEXT.md`, `backend/handler/metadata/learning/evidence_merge.py`, `docs/METADATA_CATALOG.md`]

### Unsafe similarity outweighs identity conflict

Run the structured veto before ranking and retain the specific veto in review inputs. The existing resolver returns OPEN for such conflicts. [VERIFIED: `backend/handler/metadata/learning/scan_decision.py`, `backend/handler/metadata/learning/features.py`]

### Calibration overclaims sparse data

Fit only on calibration data, evaluate only on held-out data, report bin counts and coverage, and use descriptive safety levels if support is insufficient. [VERIFIED: `90-CONTEXT.md`]

### GB pilot is misrepresented as model quality proof

The three-title observation is functional evidence for a transferred naming pattern only. It is excluded from independent quality, calibration, throughput and load denominators. [VERIFIED: `90-CONTEXT.md`]

## GB Pilot and Root UAT Boundary

The GB pilot statement is fixed: after two confirmations, normal quick scan found three previously unknown titles using real LaunchBox catalog entries, with IDs persisted. After withdrawal, a fresh capture left all three OPEN. It is not independent quality or load evidence. [VERIFIED: `90-CONTEXT.md`]

Produce a Root-owned Dev-only UAT document, but do not run it. It requires a named limited platform selection, read-only source-directory confirmation, independently new held-out titles, persisted provider-ID checks, confirmation then withdrawal verification, unsafe-case reason checks, frozen candidate/catalog/model versions and a stop condition after an unexpected provider error. It must prohibit full-library scans, mass provider calls, private paths, ROM names and access data in Git. [VERIFIED: `90-CONTEXT.md`, `docs/analysis/learning-phase89-uat-handoff.md`]

## Plan Topology

The phase needs six executable plans, below the eight-plan limit.

| Plan | Wave | Depends on | Outcome |
| --- | ---: | --- | --- |
| 90-01 | 1 | none | Freeze reference ranker/resolver contract and Phase 90 versioned fixture extension, arm identity and split guards. |
| 90-02 | 2 | 90-01 | Implement pure evidence eligibility, negative handling, provenance/revocation filtering and protected conflict gates without scanner activation. |
| 90-03 | 2 | 90-01 | Implement frozen four-arm evaluation and exact/alias-separated metric report on the same held-out cohort/candidates. |
| 90-04 | 3 | 90-02, 90-03 | Add calibration/report-only safety levels and privacy-safe Active Learning reason/priority inputs. |
| 90-05 | 4 | 90-02, 90-03, 90-04 | Update architecture/evaluation documentation with evidence ownership, comparison limits, GB pilot and no-activation gate. |
| 90-06 | 5 | 90-05 | Run only allowed typecheck/lint/build, then write truthful verification and Root UAT handoff. No tests, scans, browser, services or provider calls. |

## Validation Architecture

No new tests may be authored or run before Live UAT. Plans must not include test waves, test runners, browser checks, NAS scans or provider requests. Pre-UAT evidence is limited to relevant typecheck, lint and build commands, with commands and pass/fail summaries only. [VERIFIED: job instructions, `90-CONTEXT.md`]

The developer runner is not a substitute for post-UAT regression tests or live quality evidence. The 100,000/500,000 and multi-million measurements remain Root-owned open evidence. [VERIFIED: `90-CONTEXT.md`, `docs/analysis/learning-phase89-uat-handoff.md`]

## Security Domain

| Threat | Mitigation |
| --- | --- |
| Training-data tampering | Validate origin, lifecycle, independence, version and protected context before fitting. Reject revoked/conflicted evidence. [VERIFIED: `90-CONTEXT.md`, `evidence_lifecycle.py`, `evidence_merge.py`] |
| Cross-platform or edition misassignment | Enforce platform, serial, sequel, edition, region and language vetoes before ranking. [VERIFIED: `features.py`, `scan_decision.py`] |
| Probability misrepresentation | Preserve ordinal ranks, and label calibrated output with held-out coverage, reliability, Brier and sample limits. [VERIFIED: `90-CONTEXT.md`, `ranker.py`] |
| Sensitive data disclosure | Use approved safe fixtures and digests/codes only. Exclude private paths, ROM names, payloads and credentials. [VERIFIED: job instructions, `90-CONTEXT.md`] |
| Unauthorized behavior change | Do not activate a model or alter fallback without later gates and human approval. [VERIFIED: `90-CONTEXT.md`] |

## Assumptions Log

| # | Claim | Risk if Wrong |
| --- | --- | --- |
| A1 | A lightweight calibration mapping can be implemented with the Python standard library while meeting final metric requirements. [ASSUMED] | Defer calibrated outputs and report safety levels if the pure implementation cannot be made auditable. |
| A2 | Multilingual semantic similarity need not be introduced if the frozen evidence does not demonstrate bounded gain. [ASSUMED] | Keep it an evaluator-gated option, not an acceptance claim. |

## Open Questions

1. **What threshold and error-risk/calibration budgets permit later activation?**
   - The phase prohibits activation and requires predeclared budgets plus human approval. [VERIFIED: `90-CONTEXT.md`]
   - Recommendation: persist budget fields as unset, do not invent thresholds.

2. **Does the safe fixture support meaningful calibration bins?**
   - Phase 88 has train/calibration/held-out partitions but is intentionally small. [VERIFIED: `backend/tools/phase88_learning_evaluation.py`, `90-CONTEXT.md`]
   - Recommendation: mark calibration unavailable or use descriptive safety levels when bins are sparse.

3. **Does a bounded multilingual semantic feature help independently held-out cases?**
   - It cannot override protected conflicts and no heavyweight dependency is approved. [VERIFIED: `90-CONTEXT.md`]
   - Recommendation: evaluate it only with frozen fixtures if they can exercise it, otherwise defer it.

## Sources

### Primary

- `90-CONTEXT.md`, locked phase decisions and scope.
- `/home/d1sk/ki-run/tasks/za-lernmodell-intelligence-community-gesamtausbau.md`, Phase C and Active Learning/model-quality/data-origin contract.
- `backend/handler/metadata/learning/ranker.py`, present reference ranker.
- `backend/handler/metadata/learning/scan_decision.py`, resolver, candidate outcomes and OPEN fallback.
- `backend/handler/metadata/learning/evidence_lifecycle.py`, local evidence lifecycle and negative derivation.
- `backend/handler/metadata/learning/evidence_merge.py` and `docs/METADATA_CATALOG.md`, Community provenance, independence, withdrawal and rollback.
- `backend/tools/phase88_learning_evaluation.py`, offline fixture/split/metric boundary.
- `docs/BACKEND_ARCHITECTURE.md` and `docs/analysis/learning-phase89-uat-handoff.md`, current runtime and Root handoff contracts.

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH, all recommended components are repository-owned.
- Architecture: HIGH, resolver, lifecycle, candidate and Community paths were inspected directly.
- Evaluation quality: MEDIUM, the reproducibility contract exists but real-library evidence is deferred.
- Calibration and semantic gain: LOW until disjoint fixture evidence is sufficient.

**Research date:** 2026-12-28
**Valid until:** 2027-01-27, unless a learning or catalog contract changes first.
