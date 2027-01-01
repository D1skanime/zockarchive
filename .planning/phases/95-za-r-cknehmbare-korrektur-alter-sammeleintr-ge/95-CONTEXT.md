# Phase 95: Reversible collection correction

## Decisions

- D-01: Restrict selection to one existing aggregate and its mapping-bound subtree. Preview identifies the aggregate, uniquely evidenced children, existing individual entries, multidisc groups and reasoned conflicts; names alone do not establish identity.
- D-02: Revalidate authorization and current source, mapping, catalog and relationship evidence under the Phase 94 fences immediately before explicit confirmation. Incomplete, ambiguous or stale evidence fails closed.
- D-03: Preserve the aggregate, metadata, media, user relationships and history. Reuse proven existing children; do not duplicate or use irreversible promotion. Source files remain read-only.
- D-04: Durable idempotent execution, per-item progress, restart and guarded undo must not overwrite later changes. Explicitly report conflicts and reacquire fences on recovery.
- D-05: Phase 94's guards remain closed until real participating readers and writers, missing-row inserts, lock ordering, transaction isolation and supported dialects are audited and demonstrated. No claim that its selected synthetic probes cover all paths. Direct SQL and external file writers are outside its fence.
- D-06: Each visible new or changed component has a story in the same plan with normal, empty, long/many and error states. The actual view story under Im Einsatz covers desktop, tablet and mobile in the page composition wave. Search existing primitives, shared components and stories first. Record all usages of modified components and whether each changes or retains appearance. Order primitives, composites, page; stages not needed may be omitted.
- D-07: Each plan runs in a fresh gsd-executor. At every wave use targeted existing checks or isolated probes, record actual revision, commands, results, dependencies and open cases in WAVE-N-CHECKS.md. Run and commit the job story counter per wave before proceeding. No new durable tests or complete suites before human acceptance. The human alone performs browser UAT. Do not access real NAS or real user data, call external services, run full scans, deploy, merge or release.
- D-08: Update domain comments and backend/frontend architecture alongside implementation. Production files target at most 500 logical lines; explain necessary exceptions and never exceed 1000. Existing large files require focused extraction.
- D-09: A short human Wave UAT is required once the end-to-end flow is independently usable, at a clean commit, using a small isolated dev dataset. The final UAT checks cross-wave interactions. No other checkpoints.

## Existing work and boundaries

Phase 93 supplies mapping-bound inventory and conservative grouped classification, not correction. Phase 94 supplied catalog fences and a dormant visibility boundary; its verification explicitly describes selected evidence and gaps. Read 94-VERIFICATION.md, 94-FOLLOWUP-CONTRACT.md, 94-LOCK-CONTRACT.md and 94-BOUNDARIES.md. The 94 DRAFT files are unexecuted preparatory work, not evidence or implementation. There is no existing Phase 95 implementation. Actual database/filesystem effects cannot share a single transaction; avoid filesystem writes and document any irreducible crash reconciliation.

## Deferred Ideas

Folder-context learning and a model candidate are separate assignments.
