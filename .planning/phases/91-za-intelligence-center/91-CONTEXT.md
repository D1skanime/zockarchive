# Phase 91: ZA Intelligence Center Review Queue - Context

**Status:** Implemented; technical checks recorded, human Dev UAT pending
**Mode:** Autonomous, job 261228-0925

<domain>
## Phase Boundary

Deliver the first approved Phase D stage: durable, consolidated review cases, their detail view and server-bound bulk reservation for review. The approved Phase D task and overall plan remain binding for this stage. Scan history, quality and model comparison, and training and model administration are later implementation stages, not removed requirements.
</domain>

<decisions>
## Implementation Decisions

### Review cases
- Persist and consolidate repeat evaluations of the same domain decision without merging distinct game identities, editions or independent evidence. Treat cases without plausible candidates separately.
- Expose candidates, decisions, reasons, provenance, conflicts, and available model and catalog versions. Reuse existing confirmation, correction and revocation flows.
- Explain qualitative priority separately from measured quality. Rank is not probability and unsupported learning-gain estimates are unavailable.

### Bounded operations
- Search, filters, ordering and pagination execute server-side, with stable ordering and pages of 50 or 100. Support platform, period, status and model version.
- Selection across pages is bound on the server to filters, revision, instance and permissions. Require preview, change detection, confirmation and result. Do not transmit full datasets or large ID lists.
- The first bulk action reserves cases for review only. It cannot create training labels or change game identities.
- Document and measure query plans, indexing, query count, history compaction and relevant aggregate updates with bounded synthetic data. Do not run 100k or 500k profiles.

### Interface and boundaries
- Follow the approved Intelligence Center sketch for navigation, terminology, interaction and responsive behavior. Reuse existing ZA search, components, roles and manual assignment flows. Sketch figures are illustrative and must not appear as live metrics.
- Explicitly check plans against the job and sketch before execution. Keep the scanner independent of dashboard and bulk-management availability.
- Do not create or run tests, stories or browser harnesses before human live UAT. Run applicable typecheck, lint and build; the human performs Dev browser acceptance.
- Preserve local and approved community knowledge boundaries; no model activation, release, merge, push, production or real NAS access.

### Agent discretion
- Choose technical details consistent with existing contracts and these constraints without further permission questions.
</decisions>

<code_context>
## Existing Code Insights

- `backend/models/metadata_learning.py` owns durable local evidence, links and ranker state; `backend/endpoints/metadata_learning.py` and manual match endpoints expose established mutation paths.
- `backend/handler/metadata/learning/scan_decision_models.py` contains bounded decision contracts. `phase90_review_inputs.py` is offline-only and does not persist cases or identities.
- Scan operations and checkpoint attribution exist; their retention and identity contracts must be inspected before designing durable projections.
</code_context>

<specifics>
## Specific Ideas

The user approved the sketch at `~/ki-run/tasks/za-intelligence-community-sketches/za-intelligence-center.html`, including review filters, problem groups, list/detail interaction, page sizes and reservation preview. Later-stage tabs must not imply unavailable functionality or show fabricated metrics.
</specifics>

<deferred>
## Deferred Implementation Stages

- Scan history, coverage and quality metrics and same-cohort model comparison, relying on versioned scan/event data produced or preserved here.
- Resource-bounded training and model administration, relying on genuine evaluation and lifecycle contracts; no automatic promotion.
- Storybook and tests after live acceptance; separate authorization for 100k/500k load runs.
</deferred>
