---
phase: 92
plan: 06
status: complete
subsystem: editorial-consequences
provides:
  - Protected conflict facts and bounded asynchronous analysis of possible local links.
  - Read-only withdrawal preview with explicit unknown reach and activation boundary.
affects: [92-07, 92-08]
---

# Conflict consequences and withdrawal facts

An individual conflict read identifies its recorded generation, revision,
identity or group membership and a possible accepted local link. Group analysis
runs in the low-priority queue, with at most one job per actor, a consistent
snapshot, 100-identity pages and revalidation of the active generation and group
revision. It returns only aggregate possible local links and snapshot age, not
member lists. The view labels these as possible effects and recipient reach as
unknown. Composite indices support the identity page and local-link lookup.

A stable review-priority sort and qualitative potential-risk filter now distinguish
confirmed identity conflicts and recorded description conflicts against the active
base from unknown reach; this is not a measured-harm estimate. Group analysis
also counts stored catalog evidence and signals possible scan-case association.
Global local facts require both administrator status and ROM read scope.

A protected withdrawal preview identifies the active evidence generation and
revision, makes no changes, and states that recipient effects require package
activation. The existing generation panel exposes that preview when curation is
enabled. Existing generation activation and rollback increment the community
projection token; semantic withdrawals remain effective after rollback. Approval,
revision-bound publication, signature and recipient import remain Plans 07–08,
not properties of this preview.

Isolated MariaDB and PostgreSQL observations with 230 and 2000 synthetic group
identities returned one possible link and detected stale revisions. They used
16 and 50 SQL statements respectively, including validation, with page-based
rather than member-based growth. EXPLAIN selected the added indices in the
2000-row samples; PostgreSQL chose a sequential scan for 230 members. A
synchronous RQ execution against disposable Redis checked serialization and result
retrieval. A small SQLite activation/rollback observation kept an independent
community record and local link while advancing projection versions. It did not
exercise separate recipient import, local manual-metadata persistence or worker
crash recovery. Large datasets and concurrent writers remain unmeasured. Scoped
Trunk, locale parity, frontend typecheck and build passed. No tests, browser,
live provider or durable runtime was used.

At this handoff, the later evidence and package work remained open. Subsequent
Plan 07/08 observations established semantic withdrawal handling across
namespaces, rollback and later snapshots, including a separate recipient. Root
browser UAT and separately gated large-scale measurements remain pending.
