---
phase: 92
plan: 02
subsystem: editorial-lists
provides:
  - Revisioned private contributions, bounded editorial reads and decision history.
  - Explicit evidence conflicts, individually reviewed identity candidates and description disputes.
affects: [92-03, 92-04, 92-05, 92-06]
---

# Editorial queue and conflict contracts

Protected contribution lists expose stored field state, filter and sort on the
server and bind cursors to the request. Provider labels are transactionally
updated for edits and built for historical fields in bounded batches. An
incomplete provider projection is explicit. Field writes require the expected
revision for existing records, while a new field accepts zero or an omitted
revision for older clients. Events retain the actor and previous revision data;
historical decisions before migration remain unknown. Comparison returns a
current catalog value only when one exists. New drafts reuse an accepted local
identity and reject an already selected identity instead of merging contexts.

The bounded conflict overview merges recorded evidence conflicts, candidate
provider or identity collisions and explicitly marked description disputes.
Candidate assessments and description dispute decisions require individual
revision-checked action; neither changes catalog data or trains a model. The
description dispute retains its comparison generation and remains blocked after
an edit until explicitly resolved. Unknown risk is not guessed. Provider-ID
approval now uses a separate per-contribution, generation- and group-revision-bound
workflow; a candidate assessment by itself is not such an approval. The private
export additionally gates evidence on explicit public context and review; it is
not a revision-bound publisher release.

Small synthetic SQLite, MariaDB 11 and PostgreSQL 16 observations, migration
upgrade/downgrade, query counts and their limits are recorded in 92-RESEARCH.md.
Provider-filtered 50/100-row pages each used two SQL statements in SQLite; tied
conflict timestamps yielded distinct results in both directions. Protected routes
use the existing read/write scopes and curation/owner gate. Targeted Trunk,
frontend typecheck and production build passed. No test suite, browser, external
provider, NAS, production runtime or deployment was used. Concurrent behavior,
large-scale performance, impact analysis and the later UI, selection, execution,
evidence and publisher workflows are not established by these observations.
