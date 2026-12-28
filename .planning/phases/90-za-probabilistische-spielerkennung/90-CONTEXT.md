# Phase 90: ZA Probabilistische Spielerkennung - Context

**Gathered:** 2026-12-28
**Status:** Ready for planning
**Mode:** Autonomous, job `261228-89e0`

<domain>
## Phase Boundary

Phase 90 evaluates, but does not automatically activate, an evidence-aware
probabilistic candidate-ranking path. It freezes the existing
`LocalLearningRanker` and its actual scanner integration as the reference,
then compares the identical independent cohort with no transfer, personal
transfer, and personal plus verified community transfer. The work retains the
existing provider search, candidate projection, aliases and local correction
lifecycle. It makes uncertainty and its reason usable by the future
Intelligence Center without implementing that surface.

The phase excludes Phase D and E interfaces, actual NAS scans, provider bulk
requests, Dev-library migration, production, release, merge, push, and the
100,000/500,000 scale runs. The GB pilot is retained only as a bounded
functional observation, never as an independent quality or load result.
</domain>

<decisions>
## Implementation Decisions

### Reference and comparison conditions
- Freeze the current `LocalLearningRanker`, `ScanDecisionResolver` decision
  semantics and frozen candidate inputs as an explicit reproducible reference.
- Use one immutable held-out cohort, candidate basis, seed, catalog generation,
  model version and metric definitions for every comparison condition.
- Report reference, no-transfer, personal-transfer, and personal-plus-verified-
  community-transfer separately. Do not promote a candidate model automatically.
- Report exact catalog and alias matches separately from learned transfer; do
  not let an exact repeat claim a transfer improvement.

### Evidence, provenance and revocation
- Only independently confirmed local corrections are personal training labels;
  explicit counterexamples are negative labels and proposed or unresolved
  alternatives remain unknown.
- Preserve platform, provider, source, game identity, edition family,
  generation, independence key, model version and lifecycle status at every
  training/evaluation boundary.
- Use community evidence only when the active approved generation, provenance,
  independence and non-conflict rules already make it eligible. Personal
  corrections retain precedence.
- A local retraction, community withdrawal, conflict or rollback immediately
  excludes its derived evidence. Reversion cannot revive invalid evidence.

### Safety and uncertainty
- Serial, platform, sequel, region/language and edition conflicts veto semantic
  similarity and transfer rather than being outweighed by it.
- The existing exact/suggestion/OPEN fallback stays available. Candidate-poor,
  unknown and unsafe cases stay OPEN or a suggestion with attributable reason.
- Rank values are never exposed as probabilities. Only a separately calibrated
  decision may report probability, with Brier score, reliability bins,
  coverage and sample size; thin evidence receives descriptive safety levels.
- Produce durable, privacy-safe review-ready reasons and priority inputs, not a
  new user-facing queue. Phase D owns the UI and operator workflow.

### Evaluation and Root UAT
- Publish Top-1, Top-3, precision, wrong-assignment rate, automatic coverage,
  open/suggestion outcomes and sample counts for the independent cohort, with
  exact/alias exclusions stated beside transfer metrics.
- Calibration belongs to its disjoint calibration slice and is evaluated on the
  held-out cohort. The reference remains active unless predeclared quality,
  error-risk and calibration budgets are met and human approval later permits
  activation.
- Document a Dev-only Root UAT procedure with a named, limited, read-only NAS
  selection, independent new titles, protected source folders, persisted
  provider IDs, confirmation, withdrawal and unsafe-case checks. It is a
  preparation only, not authorization to scan the NAS in this phase.
- Reuse the GB pilot statement precisely: three unknown titles were found after
  two confirmations by normal quick scan from real LaunchBox entries and IDs
  persisted; after withdrawal, a fresh capture left all three OPEN.

### the agent's Discretion
- Choose the smallest coherent modules, schemas and offline fixture extensions
  that meet these constraints. Do not introduce a heavyweight ML dependency or
  semantic model unless the frozen evidence demonstrates a bounded need.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/handler/metadata/learning/ranker.py` provides the deterministic,
  explicitly uncalibrated `LocalLearningRanker` reference.
- `ScanDecisionResolver`, bounded candidates, evidence merge and lifecycle
  modules already preserve exact, suggestion and OPEN behavior.
- Phase 88 supplies the versioned fixture and identity/family-safe offline
  evaluation runner. Phase 89 supplies full-version cache identity and the
  Root-owned isolated-service boundary.
- The active community projection, retraction and rollback paths retain
  generation-qualified provenance and semantic independence keys.

### Established Patterns
- The resolver is the sole learning decision boundary and fails OPEN while
  ordinary provider detection remains available.
- Personal evidence wins over community observations; revoked/conflicted
  evidence is excluded from active projections.
- Backend architecture documentation records decision contracts and provenance;
  development utilities belong in `backend/tools/`.

### Integration Points
- Training/rebuild flows live in `evidence_lifecycle.py` and `repository.py`.
- Candidate and scanner decisions flow through `candidates.py`, `evidence_merge.py`,
  `scan_decision.py` and `scan_metadata_context.py`.
- Phase 88 fixture/runner and the learning architecture documentation are the
  evaluation and handoff extension points.
</code_context>

<specifics>
## Specific Ideas

The human supplied the complete Phase C contract in
`za-lernmodell-intelligence-community-gesamtausbau.md`, including the locked
Active Learning, model-quality and data-origin requirements. No browser work or
new tests are allowed before Root UAT. Typecheck/lint/build are the technical
pre-UAT evidence for this job.
</specifics>

<deferred>
## Deferred Ideas

- Intelligence Center and Active Learning user interfaces, bulk selection and
  review operations belong to Phase D.
- Community editorial workflows belong to Phase E.
- 100,000/500,000 and multi-million scale measurements remain Root-owned open
  evidence, and are not run in this phase.
</deferred>
