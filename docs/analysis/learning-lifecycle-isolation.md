# Learning lifecycle isolation

## Decision and evidence boundary

The local learning lifecycle remains synchronous and transactional. No durable
rebuild job is introduced in this phase. This is a deliberate no-change decision,
not a service-performance claim: the approved isolated MariaDB and cache profile
from [learning-service-profile.md](learning-service-profile.md) has not been
available to this job, so there is no measured rebuild duration, lock time,
statement count, queue age, restart, or backlog observation that could justify
moving lifecycle work out of the confirmation transaction.

Phase 88 in-process readings are not lifecycle service evidence. The source
review in [learning-read-path-query-evidence.md](learning-read-path-query-evidence.md)
also retains the synchronous rebuild pending the same evidence. The existing
scan-operation dispatcher is therefore recorded as a future reuse candidate,
not connected to learning state.

## Current authority and version contract

`MetadataLearningRepository` writes confirmations and retractions in the same
transaction as `LearningEvidenceLifecycle.rebuild()`. The lifecycle reads active
confirmation evidence, replaces the materialized exact-link and candidate
projections, recomputes the local ranker state, then increments
`derived_state_version` and flushes. The transaction exposes either the prior
complete projection or the new complete projection. It never commits an
authoritative correction or retraction beside a stale local derived projection.

This gives the current immediate local authority boundary:

| Authoritative change                                                              | Immediate effect                                                                              | Derived-output rule                                                                     |
| --------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Confirmation or correction                                                        | The confirmed event and replacement retractions commit with one rebuilt projection.           | A prior derived-state version cannot be used after the commit.                          |
| Retraction or context/link revocation                                             | The active event is withdrawn and the replacement projection commits in the same transaction. | The retracted target is absent from the committed exact-link and candidate projections. |
| Local ranker version change                                                       | `ensure_current_state()` rebuilds before any resolver state is returned.                      | Resolver receives the current model version or returns OPEN if the read fails.          |
| Community activation, retraction, rollback, contradiction, or validity transition | The Community snapshot token changes independently of local state.                            | Resolver re-reads the snapshot and does not use output unless its token remains stable. |

The scan resolver reads the local derived-state version and model version before
its local and Community projection reads, then reads local state again and
obtains a second Community snapshot. A mismatch yields `OPEN` with
`learning_state_changed` or `community_snapshot_changed`; missing or failed
local access yields `missing_learning_state` or `learning_state_unavailable`.
The scan context catches any remaining resolver failure and emits the same
attributable `learning_state_unavailable` OPEN result. OPEN supplies no learned
target, so conventional provider detection continues. Provider-qualified valid
local assignments remain available only from a coherent projection.

## Required invalid-state rule

For a future decoupled rebuild, an authoritative mutation must first commit a
local authority revision that makes every earlier derived projection ineligible.
A projection may become readable only when its local revision, model version,
and Community generation, projection, and validity tokens match the scan's
single stable snapshot. Missing, stale, contradictory, failed, duplicate,
restarted, or backlogged work must remain invalid and yield the OPEN fallback.
No TTL, queue acknowledgement, or eventual retry is an authority substitute.

Any later reuse of `scan_operation_dispatch.py` must prove a revision-bound
claim, idempotency identity, worker recovery record, and stale-result rejection
without making scanning depend on Redis or worker availability. It must also
retain the existing provider-qualified outcome and conventional detection path.

## Isolated evidence status and Root handoff

The following evidence is **open**, because no approved disposable MariaDB/cache
harness, service image, credentials, or temporary main archive was available:

| Required observation                                                 | Status | Required Root report fields                                                                                                                          |
| -------------------------------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Confirmation, correction, retraction, rollback, and rebuild duration | Open   | p50/p95 duration, row counts, statement fingerprints, lock wait/hold time, RSS, and resource limits for 100k and 500k profiles.                      |
| Parallel scan during each authority transition                       | Open   | Scan decision level/reason, local and Community tokens before/after, conventional-detection continuation, query counts, and latency.                 |
| Queue age, worker failure, restart, duplicate claim, and backlog     | Open   | Job identity/revision, claim outcome, queue age/depth, recovery state, stale-result rejection, and OPEN reason.                                      |
| Hardware and resource envelope                                       | Open   | CPU model/count, memory, OS, Python/dependency versions, 3,600-second CPU, 5,400-second runtime, 4 GiB RSS, 200,000-entry, and 256 MiB cache limits. |

Root must run the immutable main-before revision
`44262e34b8caf1276f7f41c1001469d564c5172a` and the final branch-after revision
through the identical `100k` and `500k` fixture, disposable schema/cache
namespace, frozen provider seam, and concurrent scan/UI workload specified in
[learning-service-profile.md](learning-service-profile.md). The report must
capture correction, retraction, catalog rollback, version change, restart,
worker failure, and queue backlog. No GPU is required by this lifecycle; any
future worker decision must remain within the reported CPU, memory, runtime,
and cache limits.

Until those reports exist, the synchronous transaction is retained. This keeps
learning, service, queue, and resource failures out of the scan availability
path without claiming an unmeasured interactive-path budget or a completed
durable-job recovery proof.

## Static inspection receipt and recovery boundary

The current source inspection confirms that parallel or later scans compare the
local derived-state and Community tokens before using a learned result. A local
version change returns `learning_state_changed`; a Community token change
returns `community_snapshot_changed`; an unavailable lifecycle read returns
`learning_state_unavailable`. The scan context preserves that reason when it
contains the resolver failure. These are code-path findings, not observations
from a running MariaDB, cache, queue, or worker.

The existing synchronous transaction has no queue age, worker restart, worker
failure, duplicate-job, or backlog state. If it rolls back, neither the
authoritative event nor its rebuilt projection is committed. If it commits, the
derived-state version advances with the complete projection. This prevents a
retracted target from being reintroduced by uncommitted work, but it does not
prove lock duration or interactive capacity. Those remain Root-only evidence.

No test suite, browser automation, provider, NAS, persistent service, Docker,
queue operation, deployment, or GPU action was run for this record. Static
Python compilation and scoped Trunk checks validate syntax and source style
only. They do not replace the pending isolated failure and recovery exercise.
