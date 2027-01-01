# Source coverage (original scope, superseded)

The operator has approved a split. The table below records the original scope
only and does not represent coverage of the narrowed foundation phase. The five
drafts are not executable plans. A fresh source audit and independent plan
review are required before execution.

## Narrowed phase coverage, pending independent review

Independent review rejected the six revision drafts: the relation-writer and
completeness plans bundle unbounded families and do not establish executable
file ownership or bounded checks. The table is a proposed allocation, not a
passed source audit. These revision drafts are not executable plans.

| Source | Item | Draft plan coverage |
| --- | --- | --- |
| Goal / 270101-ac35-FOUNDATION | Public/physical readers and caches | 95-01 |
| Goal / 270101-ac35-FOUNDATION | Known bulk writes and missing-owner insert boundary | 95-02 |
| Goal / 270101-ac35-FOUNDATION | Identified archive, transfer and manifest writers | 95-03 |
| Goal / 270101-ac35-FOUNDATION | Relation writers, cascades and inventory completeness | 95-04, 95-05 |
| Goal / 270101-ac35-FOUNDATION | Database evidence and follow-up handoff | 95-06 |
| Context D-01 to D-04 | Constraints on future correction, not an implementation in this assignment | 95-01 to 95-06 |
| Context D-05 | Guards remain closed; evidence and unsupported coverage explicit | 95-01 to 95-06 |
| Context D-06 | Stories for visible changes | Not applicable to intended backend-only work |
| Context D-07 | Per-wave checks, story counter, no new tests or browser | 95-01 to 95-06 |
| Context D-08 | Domain documentation and decomposition | 95-01 to 95-06 |
| Context D-09 | Human UAT once a usable flow exists | Deferred to UI follow-up |

Completeness of actual reader and writer paths is not yet established. The
independent reviewer must assess whether these plans cover the approved scope
and whether their task boundaries and probes are sufficiently concrete. The
plans do not authorize enabling either guard.

| Source | Item | Plans |
|---|---|---|
| Goal | Reversible single-aggregate correction | 01-05 |
| Requirement | Job 270101-ac35 | 01-05 |
| Context D-01 | Scoped preview, identities, conflicts, multidisc | 01, 03, 04 |
| Context D-02 | Current evidence, authorization, explicit confirmation | 01-03 |
| Context D-03 | Preservation, reuse, no destructive promotion or NAS writes | 01-03 |
| Context D-04 | Idempotency, recovery and guarded undo | 01-05 |
| Context D-05 | Coverage, lock order, isolation and dialect gates | 01-03 |
| Context D-06 | Per-component and page stories, component reuse | 04-05 |
| Context D-07 | Per-wave evidence, story counter, no new tests, no browser | 01-05 |
| Context D-08 | Documentation and decomposition | 01-05 |
| Context D-09 | Human Wave UAT at usable clean commit | 05 |

No Phase 95 research file exists. Phase 94 follow-up and lock contracts are mandatory inputs; drafts are preparatory rather than execution evidence. Folder-context learning and model candidate are deferred.
