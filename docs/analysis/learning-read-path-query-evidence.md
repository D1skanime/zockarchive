# Learning read-path query evidence

## Decision record

This record is the query-change gate for the learning-assisted scan path. It
does not treat Phase 88 in-process measurements as MariaDB evidence. The only
approved service-profile contract is
[`learning-service-profile.md`](learning-service-profile.md), which requires
the exact main-before and branch-after observations from a private,
disposable MariaDB and cache harness.

No approved harness, credentials, temporary main archive, or JSON service
profile report was available when this decision was made. Consequently, the
required cardinalities, statement counts, `EXPLAIN` rows examined,
selectivity, p50/p95 latency, throughput, RSS, and cache metrics are all
**not observed**. No numeric estimate in this document is a service claim.

| Proposed change                       | Read-path predicate, ordering, or join                                                                                                     | Before evidence | Decision                           | Reason                                                                                                                                                                                                                                                                   |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | --------------- | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Candidate projection or batch         | `platform_id`, normalized token membership, candidate-token join, match count descending then `event_id` and `id` descending, capped at 24 | Not observed    | Reject, retain current query       | The existing platform/token lookup index and bounded page already cover the known shape. No profile identifies repeated cost or a more selective predicate.                                                                                                              |
| Community evidence snapshot reduction | Active generation per namespace, active evidence by generation/platform/provider/state, ordered by evidence key                            | Not observed    | Reject, retain current snapshots   | `LearningEvidenceMerger` deliberately reads retractions and per-provider snapshots so its token reflects activation, rollback, retraction, and validity state. A batch or cache cannot be selected without proving it preserves that boundary and reduces material cost. |
| Exact-reference projection reduction  | Active generation per namespace, active evidence by generation/platform/state, exact source-context comparison, ordered by evidence key    | Not observed    | Reject, retain current projection  | The exact-reference read is independently tokened and fails closed for ambiguity or invalidity. No measurement proves duplicate work or a safe shared result.                                                                                                            |
| Local model/version read              | Personal derived-state version and active candidate projection consumed by the scan resolver                                               | Not observed    | Reject, retain current read        | A token-first cache placement would need to retain immediate local correction invalidation. No before profile identifies it as dominant.                                                                                                                                 |
| Lifecycle rebuild change              | Active confirmations materialize candidates and candidate tokens inside the existing lifecycle transaction                                 | Not observed    | Reject, retain synchronous rebuild | No isolated rebuild duration, lock, or queue evidence supports moving authority work off the transaction.                                                                                                                                                                |
| Alembic index                         | Any new predicate/order/join index                                                                                                         | Not observed    | Reject, no migration               | Existing candidate-token and community-evidence lookup indexes match the known filters. A new index would add write cost without retained selective `EXPLAIN` evidence.                                                                                                  |

## Known SQL shapes, not performance observations

The following fingerprints are source-derived review targets only. The
isolated runner hashes normalized statements at execution time, so it will
replace these descriptions with value-free fingerprints and supported plan
rows when Root provides the approved harness.

| Caller                                                 | Query shape                                                                                                                                                               | Boundedness and authority tokens                                                                                  | Required profile fields before reconsidering                                                                                                  |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| `LearningCandidateProjection.query()`                  | Candidate rows join candidate tokens on candidate ID, filter both tables by platform and token set, group by candidate, deterministic count/event/ID order, `limit <= 24` | Platform-scoped, token-first, hard candidate-page cap                                                             | Fingerprint, token fan-out/cardinality, count per decision, `EXPLAIN`, examined rows, selectivity, p50/p95 and concurrent-load contribution   |
| `LearningEvidenceMerger._community()`                  | Distinct catalog namespaces, retraction keys, active snapshot for each supported provider namespace, lifecycle max projection version                                     | Snapshot emits generation ID, community projection version, and validity boundary                                 | Namespace/provider fan-out, statement count per decision, plans, rows examined, snapshot latency, cache effects, and invalidation comparison  |
| `LearningEvidenceMerger._community_exact_references()` | Distinct namespaces, retraction keys, active exact-reference projection for the source context, lifecycle max projection version                                          | Exact-reference token repeats generation/projection/validity state and ambiguity fails open                       | Namespace cardinality, source-context selectivity, statement count, plans, rows examined, p50/p95 and invalidation comparison                 |
| `get_active_community_evidence_snapshot()`             | Active generation joined to release by namespace; evidence joined to identity link and filtered by generation/platform/provider/state, ordered by evidence key            | Retractions, conflicts and UTC validity checks are filtered before suggestions are returned                       | Active-generation cardinality, evidence selectivity, retained `EXPLAIN`, filter cost, and retraction/rollback correctness during the same run |
| `get_active_community_exact_reference()`               | Active generation joined to release by namespace; evidence joined to identity link and filtered by generation/platform/state, ordered by evidence key                     | Source-context match, retraction and validity checks remain authoritative before an exact target can be nominated | Active-generation/evidence cardinality, source-context match rate, retained plan, rows examined, and stale-result checks                      |
| Learning lifecycle rebuild                             | Active local confirmations replace candidate and candidate-token projection rows in the caller transaction                                                                | Not a scan-query optimization candidate until rebuild lock and duration evidence exists                           | Rebuild duration, rows written, RSS, lock behavior, and correction/retraction/rollback observation                                            |

The runner's report contract records normalized SQL fingerprints, statement
counts, supported `EXPLAIN` output, scan and UI latency, throughput, RSS, and
cache counters. Its two fixed 100k and 500k profiles also include concurrent
scan workers and UI reads. It cannot be invoked without the isolated service
configuration by design.

## Accepted state: no code or schema change

No projection, batch, query rewrite, cache, or index is accepted. The current
implementation remains unchanged in:

- `backend/handler/metadata/learning/evidence_merge.py`
- `backend/handler/metadata/learning/candidates.py`
- `backend/handler/metadata_catalog/community_evidence_projection.py`

`0174_phase89_learning_profile_index.py` is deliberately absent. Creating it
without a retained selective plan would add unmeasured write cost and would
not meet the migration gate.

This preserves the existing `(generation_id, community_projection_version,
validity_boundary)` token propagation. A retraction, activation, rollback,
conflict, or validity-window transition therefore remains ineligible at the
existing projection boundary rather than being hidden by a speculative cache.

## Comparable before/after protocol remains open

The required before revision is
`44262e34b8caf1276f7f41c1001469d564c5172a`. The service-profile contract was
introduced at `edcc3aae4`; this plan makes no source-path change, so there is
no selected optimization branch-after result to claim. Root must use the same
approved disposable harness, fixture, service image/configuration identity,
hardware, resource limits, seed data, frozen provider seam, 100k/500k scale,
and concurrent scan/UI workload for both revisions.

For each scale, attach the main-before and final branch-after JSON reports and
the value-free SQL plan export. Compare fingerprint counts, `EXPLAIN` output,
p50/p95 scan and UI latency, throughput, RSS, cache entries/bytes/hits/misses/
evictions, and queue counts. The run must also demonstrate that retraction,
rollback, contradiction, and local or community version changes make stale
evidence ineligible. Until those artifacts exist, the comparison status is
**open**, not passed.

Exact Root-only commands and teardown requirements are retained in
[`learning-service-profile.md`](learning-service-profile.md). They provision
only a private disposable schema and cache namespace, never Dev, UAT,
production, providers, or NAS storage.

## Static completion receipt

The unchanged resolver, candidate, and community-projection modules compiled
successfully with a temporary Python bytecode cache. No test, browser,
provider, NAS, service, migration, or persistent-target action was run. This
static check confirms syntax only, not the still-open isolated before/after
service comparison.
