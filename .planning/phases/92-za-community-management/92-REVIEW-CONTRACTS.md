# Phase 92: review contracts and remaining acceptance

This is a review of the existing work in job 261229-3c52, not a new phase or a
claim that the open checks passed. The four approved work packages and all eight
existing plans remain. Root UAT and the owner-held external signature remain
separate actions after technical preparation; no intermediate human checkpoints.

## Scope boundaries and accountable tasks

| Scope boundary | Plan and task | Responsible implementation / migration | Acceptance |
|---|---|---|---|
| 1 catalog search and language coverage | 01, Implement bounded generation-scoped search | `metadata_catalog_search.py`, `metadata_catalog_search_index.py`, `metadata_catalog_coverage.py`; 0177, 0179 | Search contract, exact locales, generation-bound cursor, unavailable incomplete index. |
| 2 prepared metrics | 01, Prepare coverage and document ownership | `metadata_catalog_coverage.py`, coverage worker; 0177 | Batch checkpoint, active generation and projection check before current publication; stale is unavailable. |
| 3 contributions and conflict projections | 02, Implement bounded contribution and conflict reads | `metadata_catalog_editorial.py`, `metadata_catalog_conflict_overview.py`, `identity_conflict_projection.py`; 0178, 0180–0182, 0186, 0189 | Server filters and stable paging, source revision, safe detail, individual identity decision. |
| 4 selection and preview | 04, Selection contract | `editorial_selection*.py`, `metadata_catalog_selection.py`; 0183 | Owner/credential-bound stable membership, revision/action/attempt preview, bounded pages, reject stale generation and permissions. |
| 5 execution and reversal | 05, Durable execution | `editorial_job*.py`, `metadata_catalog_editorial_job.py`; 0184 | Atomic per-batch mutation/result/cursor, duplicate confirmation and undo idempotence, rights each batch, preserve committed outcomes on stop. |
| 6 dependencies and withdrawals | 06, Consequences and invalidation | `conflict_consequences*.py`, `community_retractions.py`, `metadata_catalog_handler.py`; 0185–0186, 0188–0189 | Direct/potential/unknown distinguished, active projection change and independent/local facts preserved. |
| 7 community evidence lifecycle | 07, Evidence contract | `evidence_*.py`, `community_evidence_projection.py`, `metadata_catalog_evidence_editorial.py`; 0187, 0192 | Deduplicated sources, generation/validity bound, review is not training; no private context in ordinary response. |
| 8 immutable preview and publisher | 08, Package preview and publication | `publication_*`, `withdrawal_publication.py`, `publisher_authority.py`; 0192–0197 | Exact checked snapshot and manifest, owner authority, stale source rejects finalization/download, unsigned artifacts only. |
| 9 history and recipient lifecycle | 08, History and operational handoff | `metadata_catalog_history.py`, `importer.py`, `metadata_catalog_handler.py`; 0190–0191 | Paged actual history, unknown unrecorded facts, signed recipient import, base mismatch and rollback. |
| 10 responsive UI and operational handoff | 08, Integrated responsive handoff | `frontend/src/v2/components/Community/`, `CommunityManagement.vue`, `docs/*ARCHITECTURE.md` | Typecheck/lint/build; Root desktop/mobile UAT on Dev. Stories/tests only after explicit post-UAT instruction. |

## Identity, state and transactions

`(namespace, catalog_id)` is the stable identity. `CatalogEntry.id` is only valid
with its generation. A catalog selection stores generation-local entry IDs and
entry revisions with generation and projection; contribution members store the
field's durable source ID and editorial field revision, and conflict members a
typed source key and revision. Each selection records its actor and credential,
normalized filters, generation, projection, selection revision, attempt and
membership. No filter-wide ID list is sent to the client. A preview is valid only
for this selection revision, action and attempt; it is not approval.

Generation/projection changes invalidate selection and preview. Jobs validate
again at confirmation, before execution and at each bounded batch. Mutation,
per-item result and cursor commit together. The generation is locked before
mutation; after a swap no later batch may mutate from the old preview. Already
committed results stay visible; remaining members must be reported as not applied,
not silently inferred successful. An undo batch locks the current generation and
marks remaining applied tasks `generation_changed` without changing them after a
swap. A later revision mismatch is `conflict`; duplicate undo is a no-op.
Confirmation is uniquely keyed by selection and preview attempt, results by job
and source key, and worker coordination uses locked job rows and a validation
lease. Live rights and credential validity override the snapshot on every batch.
Only task reservations are undone here; published evidence needs the existing
withdrawal and signed package lifecycle. Small MariaDB and PostgreSQL observations showed a projection swap after 100
commits, 130 explicitly skipped remainders and no later mutation. Undo after a
swap and repeated undo were also observed. Crash after batch commit and permission
loss remain open acceptance cases.

## Authority and privacy matrix

| Action | Required authority | Owner / freshness boundary |
|---|---|---|
| Catalog search and recipient import | Existing catalog read / import scopes | Active generation, import trust and role contract; ordinary installations retain authorized import. |
| Editorial list and detail | Curation flag and existing users.read | Configured curation owner restriction applies; expose only authorized safe fields. |
| Selection, preview, task confirmation and undo | Curation flag, users.read + users.write, enabled actor and valid client-token scopes | Same actor and credential; resolve live rights and compare digest at access and each worker batch. |
| Local consequence details | Above plus administrator and roms.read where local links are disclosed | Recipient reach remains unknown. |
| Publisher package confirmation/artifacts | Enabled curation, configured matching owner, administrator, users.read + users.write | Same actor and credential; generation, checked revisions and authority rechecked. No signing key or external delivery in ZA. |
| Activation / rollback | Existing generation authority and trust | Recheck active base where required and update active projection atomically. |

Existing-field writes require the expected field revision. New fields accept zero
or omitted revision only when absent; the unique `(draft_id, field, locale)`
constraint resolves concurrent creation and the losing request must be 409.
Verify the endpoint translates the uniqueness conflict correctly. Selection,
preview, job results and ordinary evidence/history use explicit safe projections;
never expose raw private source contexts, paths, credentials or provider payloads.
The manifest contains shard hashes, not original context. A package shard may
contain an original context only after explicit public-context confirmation,
distribution rights and individual approval of that exact revision; approval alone
is never consent and does not create training labels. Negative checks for every
matrix row remain acceptance work, not claimed test evidence.

## Evidence, retraction and packages

Independence uses the existing normalized identity, platform, provider and original
naming/provenance tuple, not the number of scans. Equivalent copies collapse by the
existing semantic key; distinct independent sources remain separate. Facts are
bound to generation, validity interval and projection; missing provenance or an
incomplete index is unknown. Invalidation and consequence analysis use this same
contract before any count, preserving personal corrections and independent proof.
A small fixture must include two equivalent copies, an independent record, selective
withdrawal and generation swap; old indexed counts must not appear current.

A signed manifest contains namespace, schema, sequence, mode, base digest for a
new delta or source digest for a snapshot, and ordered shard names, sizes, entry
counts and digests. The existing signer signs the exact manifest bytes outside ZA;
the existing importer verifies those bytes and shards. Publication persists the
selection, preview attempt, base generation/digest, projection, global and namespace
revision, individual field revisions and per-field result. Finalization and artifact
download check authority, freshness and expiry. A small frozen-input rebuild produced the same manifest and shard digests on
MariaDB and PostgreSQL; broader concurrency and crash behavior remain unproven.
Old unbound delta manifests retain the legacy contract and cannot be described as
base-bound. A receiver rejects a new bound delta when its current base/sequence is
wrong; an offline receiver that missed a delta therefore cannot silently skip it.
Tombstones persist through materialized descendants; valid semantic withdrawals
from active and retired generations suppress identical copies across namespaces,
including after rollback or activation of a later snapshot.
An offline receiver cannot know a withdrawal it has not received: affected remote
reach and already distributed copies remain unknown. A later snapshot must carry
applicable tombstones or fail closed; verify skipped delta, snapshot and rollback.
Small isolated MariaDB/PostgreSQL observations, including a separate temporary
recipient process and application/database, are recorded in 92-08-SUMMARY. They
are not proof of all negative cases, browser readiness or large-scale capacity.

## Capacity, recovery and measurable gates

`92-SEARCH-CONTRACT.md` is the existing title/ID indexing basis: no nonempty title
search without a ready generation-bound index and no silent full substring scan.
Server pages are 50 by default and at most 100; selection, evidence indexing and
job batches use 100. Publication emits up to 4 MiB per shard, 1 GiB and 200,000
entries per package under the existing schema limits. The combined preview streams
fields in batches of 100 with a fixed number of page-level queries, and rejects
more than 200 eligible fields for an identity. Worker CPU/RSS hard ceilings
are not yet established:
do not treat these as implemented safeguards. Target small-page query count must
not increase with 50 versus 100 rows; record actual counts, wall time and process
RSS on both supported engines. Capture actual EXPLAIN plans for each supported
filter and reject or explicitly report an unsupported unindexed pattern; no claim
that every plan is indexed follows from small fixtures. Builders checkpoint in
bounded batches and must publish only if namespace, generation and projection
still match. Migrations must have exercised upgrade/downgrade and safe interrupted
restart. Prepare 100k/500k, nine-million-text and concurrency measurement protocol
with page latency p95, queue time, RSS, database growth, CPU and throughput; run it
only on separate explicit authorization. No capacity claim from mini-fixtures.

The server enforces at most 500,000 materialized members per selection for both
filtered and explicit membership; a limited synthetic fixture verified rejection,
not capacity at that size. Unlinked idle ready/failed/stale selections expire
after seven days; explicit reset schedules the same bounded cleanup immediately.
At most 500 membership rows are removed per transaction and the worker preserves
active work and selections linked to jobs or publications. Five live unlinked
selections and five additional selections pending cleanup are allowed per actor. A
bounded owner/credential-scoped recovery list permits explicit discard without
exposing filters. Proposed operational
acceptance budgets, pending
measurement and enforcement: one active worker per job; at most one sustained CPU
core and 512 MiB peak RSS per worker in the isolated reference environment.
Audit events and published artifacts retain
their separate contract.
A prepared artifact is limited by the existing 1 GiB package limit and 4 MiB
shard buffer, and its stored bytes count toward the installation's explicit disk
quota. These are target guardrails, not currently proven limits. If the selected
reference machine cannot satisfy them, record the measurement and the concrete
bottleneck instead of inventing a successful result or launching the gated large
runs. Cleanup must never delete evidence, signed releases, local corrections, or
outcomes required for audit.

## Review continuation observations

The 230-member fixture returned 17 SQL statements for either a 50- or 100-member
package-comparison page on MariaDB and PostgreSQL. Identical frozen package inputs
produced the same manifest and shard digests. The isolated recipient application
rejected changed shard bytes, wrong base and a signed later delta with the
withdrawal delta omitted, and recognized identical reimport. Its rollback
preserved a synthetic local correction and one independent observation. The
recipient was a temporary installation, not the Dev environment or browser UAT.
A three-record, two-independent-source fixture verified that a known withdrawal
suppressed its cross-namespace duplicate after rollback and after a later signed
snapshot, while the independent record remained available on both databases.
A subsequent indexed implementation paused Community suggestions while a required
index was unavailable, resumed after bounded backfill, and advanced the global
cache revision. A 232-record observation used 16 statements and approximately
149/160 MiB process peak RSS. Candidate-page plans used an index; PostgreSQL chose
a sequential scan for the one-row tombstone table. These results are not capacity
evidence for the separately gated large fixtures.
An isolated recipient application also completed the small signed import and
rollback flow under a one-CPU, 512 MiB container limit. That observation did not
capture the container's peak usage and is not a large-scale capacity measurement.
A projection change before confirmation was rejected; after 100 committed job
items it produced 130 explicit skipped outcomes. Actor disablement after 100
items stopped mutation and reported all 230 outcomes. Duplicate undo was a no-op.
These are small observations, not production load or authorization coverage.

A small retraction-index observation on both engines treated an unindexed
tombstone as unknown for the candidate keys, recognized exactly the withdrawn
key once indexed, and blocked the affected snapshot base. The later-snapshot
observation used a separately constructed signed input; it does not establish
every publication or cross-namespace case.
