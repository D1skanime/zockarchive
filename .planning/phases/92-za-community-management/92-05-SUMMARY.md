---
phase: 92
plan: 05
subsystem: editorial-jobs
provides:
  - Revision-bound confirmation and bounded, resumable editorial task processing.
  - Paginated job outcomes, events and guarded task reversal.
affects: [92-06, 92-07, 92-08]
---

# Editorial jobs

Confirmation binds a job to its selection revision and preview attempt, with a
unique key for repeated confirmation. The worker repeats selection validation
and processes up to 100 source records per transaction, checking current rights,
source dependencies and revisions. It records excluded, conflicting and applied
items separately. Applied items create review or translation tasks only; catalog
fields and training data are untouched. Undo withdraws unchanged tasks created by
the same job and preserves later revisions. Selection deletion is blocked once a
job exists, retaining its history. The UI exposes progress, paginated results,
events, retry, undo and owner-scoped job history.

Isolated MariaDB 11 and PostgreSQL 16 observations used 230 synthetic fields.
Repeated confirmation returned one job; processing reported 227 applied, two
excluded and one changed-source conflict. Undo preserved one independently
changed task. A change before execution made the second job stale with zero
applications. The migration upgraded and downgraded on both engines. Scoped
Trunk, frontend typecheck and build passed; the build reported existing CSS and
PDF dependency warnings. No test suites, browser or external services were used.
Actual queue crashes, concurrent writers, long snapshot cost and separately gated
large data runs were not measured and require further technical verification.
