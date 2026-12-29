---
phase: 91
plan: "03"
status: complete
---

# Revision-bound review reservation

Implemented persisted actor-owned filtered or explicit selections, bounded
inclusions/exclusions, materialization and worker chunks, permission and
projection snapshots, membership/revision checks, a mandatory bounded preview,
idempotent confirmation, per-item conflict records and conditional undo.
Reservations change only the review projection and never create learning labels.
The existing low-priority scheduled worker processes up to 100 selected cases
per run. No full case dataset or large ID list is sent to the client.

Scoped Trunk and migration execution on disposable small PostgreSQL/MariaDB
baselines passed. Selection interaction and concurrency have not been exercised
in a browser or by a test suite; they remain part of human Dev acceptance and
post-acceptance testing. Large-scale throughput remains unmeasured.
