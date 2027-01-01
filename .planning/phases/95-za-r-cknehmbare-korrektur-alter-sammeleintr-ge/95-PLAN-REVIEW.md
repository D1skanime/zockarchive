# Phase 95 planning review

## Narrowed foundation review, 2027-01-01

The operator approved only the first proposed assignment in this job. Six
revision drafts were created and independently checked. They are not approved
execution plans. The first review found that they accepted unsupported paths and
dialects as a completed phase, although the authorized scope requires the
relevant coverage to be completed. The second review found that the revised
relation-writer and completeness tasks bundled open-ended families without
bounded file ownership or executable case-by-case checks. No implementation
or protection verification followed either review.

The relation-writer bundle alone spans at least these distinct ownership and
transaction families: collection and user cascades; ROM files and tracks;
notes and components; owned media and placements; save, state, screenshot and
backup paths; and history and background jobs. Each has separate entry points,
old/new-owner rules and concurrent probes. Combining them into one or two
plans would exceed the planner's 50 percent context budget and leave concrete
file ownership and acceptance cases unspecified. Public and cached readers,
bulk and missing-row insertion, scan and source fences, download relations,
and PostgreSQL, MariaDB and MySQL evidence also require bounded coverage.
The complete call inventory is not yet known, so a precise minimum number of
plans cannot honestly be asserted. The previously approved three-assignment
split does not itself authorize silently discarding any of these obligations.

Possible further cuts are (1) reader and cache coverage, (2) ROM/scan/source
and missing-row insert coordination, (3) collection and user ownership,
(4) file, component and media ownership, (5) asset and operational-history
ownership, and (6) cross-dialect integration and handoff. Each cut needs its
own concrete inventory and at most eight plans. The required dependencies and
acceptance evidence must be agreed before treating these as separate jobs.

Both guards remain closed. Phase 94 evidence is retained with its stated
limitations. The later correction API and UI assignments remain planned only.

Status: blocked on scope split. The five DRAFT files are unapproved preliminary work and must not be executed as plans.

Independent review found unconditional visibility and ROM fence guards without a concrete activation contract, incomplete reader/writer and dialect coverage, unspecified insertion fences and crash recovery, and insufficient reproducible wave checks and runtime links. Phase 94 explicitly leaves these boundaries open. Bundling their completion with the correction state machine, API and UI cannot be specified responsibly in eight executable plans before the coverage inventory.

Proposed follow-up assignments: (1) inventory and close reader, writer, insert, isolation and dialect coverage, keeping guards closed; split readers and writers further if inventory exceeds eight plans; (2) implement revision-bound preview, durable execution and undo with recovery and API on the proven foundation; (3) implement v2 UI, stories and isolated UAT. This is a proposed scope decision, not an assertion of completed implementation or verification.

## Package 1 independent plan checks

The initial four-plan package was independently reviewed and rejected for an
oversized reader task and insufficient cache invalidation evidence. The revised
seven-plan set passed an independent recheck. The inventory then identified
activity, streaming and netplay readers; their assignment to plans 05 through 07
was independently reviewed, and the compile commands were corrected. The
subsequent plan 04 revisions for sync error, progress and conflict payloads
were independently reviewed without additional blockers. These reviews assess
plans, not runtime results. Runtime evidence and remaining boundaries are in
the wave reports and verification.
