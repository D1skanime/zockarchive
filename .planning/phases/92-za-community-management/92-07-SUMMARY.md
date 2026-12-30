---
phase: 92
plan: 07
status: complete
subsystem: community-evidence
provides:
  - Resumable generation-scoped safe evidence indexing and bounded filtered pages.
  - Revision-guarded editorial decisions and local key-matched withdrawal history.
affects: [92-08]
---

# Community evidence administration

The evidence editor indexes imported active or retired generations in bounded
100-row batches. Its index keeps safe provenance, language and region labels,
validity, normalized provider and a semantic independence key, without copying
original titles or private source contexts. Active recorded observations are
deduplicated per catalog identity, platform and provider; missing provenance
makes the source count unknown. Counts are explicitly not proof of training
impact. Only represented provider references, alternative-title presence and region/edition
context become categories; unsupported naming conventions and version rules remain
explicitly unknown. Filtered, sorted
keyset pages are bound to generation, projection, filters and validity time.
Local versus official catalog trust is visible; local learning and provider data
are not mixed into this view.

Protected individual decisions bind the active generation, projection, evidence
revision and editorial revision. Approval requires an active record, safe
provenance, a review reference and current valid dates, and rejects a recorded
same-generation key withdrawal. Decisions and reasons are retained separately;
they neither alter imported evidence nor update learning projections. Withdrawal
requests remain editorial requests. Review history and local namespace/key
withdrawal declarations are paginated; the latter reports semantic validation
and does not claim cross-namespace or recipient coverage. Revision-bound release
construction and recipient verification remain in Plan 08.

Disposable MariaDB 11 and PostgreSQL 16 observations indexed 232 synthetic rows
in three batches, paged them in five requests with 20 SQL statements, and
collapsed equivalent provider spellings to one recorded independent source.
Missing provenance, missing review references, invalid validity and stale review
revisions prevented approval. The observed approval left evidence row count and
projection version unchanged. A synthetic retired generation yielded one
semantically validated withdrawal history entry. Migration 0187 upgraded and
downgraded on both engines. EXPLAIN chose the source index on MariaDB and a
primary-key index scan on PostgreSQL for the small fixture. Trunk, localization,
frontend typecheck and build passed. No tests, browser, live external provider or
durable stack was used. Concurrency, real queue interruption, cross-namespace
history completeness and large-scale behaviour remain unmeasured or unknown.

At this handoff the later withdrawal and recipient cases remained open; the
subsequent observations below address those small technical cases. Root UAT and
separately gated large-scale measurements remain pending.

A later isolated observation used three records representing two independent
sources. After selective withdrawal, a copy in another namespace remained
suppressed through rollback and a subsequent snapshot, and the independent
source remained active on both supported database engines. Retired semantic
withdrawals are consulted across namespaces; an offline recipient cannot know
about a withdrawal it has not received.

A scheduled backfill now advances one existing evidence-index batch per run
for active or retired generations with recorded withdrawals. On both databases,
a small example resumed from its cursor, reached ready, stopped retrying a
synthetic failed build and accepted explicit retry. The learning projection
now compares candidate pages of at most 100 against indexed semantic withdrawals
without materializing the historical key set. Missing or uninterpretable indexes
pause Community suggestions with an explicit unavailable state; personal learning
is preserved. Index completion advances the global projection revision and the
learning cache includes it. Small observations on both engines covered missing
index, backfill, independent evidence, cross-namespace copies, later snapshot,
more than one tombstone page and a revision change during reading. The 232-row
fixture used 16 SQL statements, approximately 149/160 MiB process peak RSS, and
showed index-backed candidate page plans. PostgreSQL chose a sequential index
table scan for the single-tombstone example; no large-scale claim follows.
