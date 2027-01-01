# Phase 95: Reversible collection correction

**Job ID:** 270101-ac35

## Approved scope change, 2027-01-01

The operator subsequently approved six sequential protection packages. This job
now implements only package 1: identify, cover and demonstrate the public and
physical readers and caches needed for a future reversible correction, while
preserving normal visibility and keeping both guards closed. Packages 2 through
6 are expressly excluded: (2) ROM, scan, source and insert fences; (3)
collections and user relationships; (4) files, components and media writes;
(5) assets and operational history writes; (6) cross-database integration and
handoff. They precede the separate correction API and interface assignments.
The older scope text below is historical wherever it conflicts with this limit.
No production catalog, real user data or NAS access is allowed. Small isolated
synthetic reader/cache probes are allowed; no new permanent tests or browser.

The operator approved splitting the original assignment into three consecutive
assignments. Phase 95 now covers only the reader, writer, insert and database
coverage actually needed by reversible correction. It builds on Phase 94,
retains valid evidence and keeps both guards closed until the protection has
been demonstrated. It must not redesign the catalog or change real inventory.
The concrete plan requires independent review. The five existing DRAFT files
describe the earlier, broader scope and are not execution plans.

The second assignment will implement revision-bound preview, execution,
recovery, reversal and their API. The third will implement the v2 interface,
Storybook and isolated UAT. Neither is implemented in this phase. The phase
handoff must identify verified contracts, evidence and remaining limitations
for those assignments. No new tests before acceptance; targeted existing
checks and small isolated probes are allowed at wave boundaries. No full scan,
release, production action or merge is authorized.

## Decisions

D-01 through D-04 specify the intended correction and constrain the protection
coverage and handoff. Their preview, lifecycle and UI implementation belongs to
the approved follow-up assignments, not this phase. D-06 applies if a visible
component is changed, which is not anticipated in this backend-only scope.

- D-01: Restrict selection to one existing aggregate and its mapping-bound subtree. Preview identifies the aggregate, uniquely evidenced children, existing individual entries, multidisc groups and reasoned conflicts; names alone do not establish identity.
- D-02: Revalidate authorization and current source, mapping, catalog and relationship evidence under the Phase 94 fences immediately before explicit confirmation. Incomplete, ambiguous or stale evidence fails closed.
- D-03: Preserve the aggregate, metadata, media, user relationships and history. Reuse proven existing children; do not duplicate or use irreversible promotion. Source files remain read-only.
- D-04: Durable idempotent execution, per-item progress, restart and guarded undo must not overwrite later changes. Explicitly report conflicts and reacquire fences on recovery.
- D-05: Phase 94's guards remain closed until real participating readers and writers, missing-row inserts, lock ordering, transaction isolation and supported dialects are audited and demonstrated. No claim that its selected synthetic probes cover all paths. Direct SQL and external file writers are outside its fence.
- D-06: Each visible new or changed component has a story in the same plan with normal, empty, long/many and error states. The actual view story under Im Einsatz covers desktop, tablet and mobile in the page composition wave. Search existing primitives, shared components and stories first. Record all usages of modified components and whether each changes or retains appearance. Order primitives, composites, page; stages not needed may be omitted.
- D-07: Each plan runs in a fresh gsd-executor. At every wave use targeted existing checks or isolated probes, record actual revision, commands, results, dependencies and open cases in WAVE-N-CHECKS.md. Run and commit the job story counter per wave before proceeding. No new durable tests or complete suites before human acceptance. The human alone performs browser UAT. Do not access real NAS or real user data, call external services, run full scans, deploy, merge or release.
- D-08: Update domain comments and backend/frontend architecture alongside implementation. Production files target at most 500 logical lines; explain necessary exceptions and never exceed 1000. Existing large files require focused extraction.
- D-09: A short human Wave UAT is required once an independently usable flow exists. This backend protection phase does not implement that flow; the later UI assignment must plan the isolated UAT. No technical intermediate checkpoints.

## Existing work and boundaries

Phase 93 supplies mapping-bound inventory and conservative grouped classification, not correction. Phase 94 supplied catalog fences and a dormant visibility boundary; its verification explicitly describes selected evidence and gaps. Read 94-VERIFICATION.md, 94-FOLLOWUP-CONTRACT.md, 94-LOCK-CONTRACT.md and 94-BOUNDARIES.md. The 94 DRAFT files are unexecuted preparatory work, not evidence or implementation. There is no existing Phase 95 implementation. Actual database/filesystem effects cannot share a single transaction; avoid filesystem writes and document any irreducible crash reconciliation.

## Deferred Ideas

Folder-context learning and a model candidate are separate assignments.
