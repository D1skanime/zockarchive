---
phase: 92
plan: 08
status: complete
subsystem: package-history
---

# Package history and delta import

New delta exports bind their signed manifest to the SHA-256 digest of the exact
base and require the next sequence. The importer validates the base under lock;
activation checks it again, while an identical verified reimport remains
idempotent. Older manifests without a digest retain their legacy unbound
contract. Delta materialization pages base entries and fetches related data in
batch; it no longer scans all generation evidence for each entry. The fixture
generator emits a consistent snapshot/update/tombstone chain.

An asynchronous contribution-selection comparison now counts only factual,
individually approved comparable fields against the selected base. Unreviewed
fields are excluded; provider IDs, evidence and incomplete new identities remain
unknown. A transactional namespace revision advances on source edits and reviews;
preview completion locks and rechecks that revision and the active generation.
It does not construct or authorize a package, and the existing task confirmation
endpoint rejects this comparison action. A four-field synthetic
observation yielded one addition, one change, one excluded and one unknown.

A protected keyset-paged history shows stored versions, base and target digest,
package type, import signature status and state. New generation events record
actor, previous generation and explicit activation or rollback transactionally.
Older events and publisher identity are unknown and are not reconstructed.
Migration 0190 and 0191 were upgraded and downgraded on disposable MariaDB 11 and
PostgreSQL 16 databases. A separate in-memory SQLite fixture exercised a signed
300-entry import, copied one stored evidence item, detected stale base and stale
activation, rejected a wrong sequence and invalid signature, retried an identical
import, selected a previous generation, and paged history. This is an isolated
measurement, not a separate recipient installation or human UAT. Large-scale
performance, concurrent generation switching and import crash recovery are not
established.

At this initial handoff, still required: revision-bound editorial package composition and preview,
exclusions and change detail, distinct publisher authorization, appropriate
withdrawal publication, publication-time revalidation of individual provider-ID
decisions, separate recipient installation through the existing import path, and phase verification.
The history does not authorize publication. Later implementation and
observations below address these items.

An individual proposed provider ID can now be checked against the current identity
index, with bounded member pages and an actor-attributed reason. Generation,
field and both group revisions are checked on approval; decisions are exposed in
field history. A synthetic collision observation rejected stale generation and
group revisions and recorded one individual approval. Migration 0193 upgraded and
downgraded on disposable MariaDB and PostgreSQL. This decision does not itself
publish or activate an identifier.

## Subsequent implementation and observations

Owner-authorized asynchronous preparation now binds a selection and preview to
its generation, projection and namespace/global source revisions. It prepares
bounded unsigned snapshot or delta shards and stores paged change details; an
individual evidence withdrawal can prepare a tombstone delta. Checked provider
identifiers, explicitly public approved evidence and new identities with approved
required fields are supported. Combined selected values are checked across pages
for duplicate normalized locales, identifiers and evidence and for per-entry
limits. A missing withdrawal index is treated as unknown. Download rejects stale
sources and expired evidence. Signing remains external and the existing import
path verifies it.

A disposable MariaDB/PostgreSQL observation prepared 235 checked changes as
231 entries in one shard, staged a signed snapshot into an empty in-process
recipient database, rejected a stale source, and prepared and activated a signed
withdrawal delta. One independent observation and the local association survived
rollback. This does not establish an independent recipient installation or live
UAT. The combined-locale observation returned unknown for duplicate normalized
locales. At that point, a full recipient installation and final operational
handoff had not yet been observed. No test suite, browser or external provider
was used.

A later synthetic observation passed the signed base and prepared withdrawal
through a separate Python process with a separate empty in-memory database. The
existing importer verified and activated both, and the independent suggestion
remained after rollback. This is process/database isolation, not a separately
installed running recipient application and not a UAT environment.

A subsequent isolated recipient application with its own temporary MariaDB and
Redis used the existing API/import lifecycle. It accepted the signed base and
withdrawal, recognized reimport, rejected modified content, wrong base and a
later delta when the withdrawal was skipped, and retained a local correction
and independent observation after rollback. Separately on MariaDB and PostgreSQL,
a later snapshot and a cross-namespace copy did not revive the withdrawn source.
This is technical evidence, not human UAT or evidence of large-scale capacity.
Root owns the Dev deployment and browser UAT; the adapter sandbox lock and empty
protected Dev catalog are explicitly not blockers for this technical handoff.

After the indexed-withdrawal change, a fresh separate recipient installation
again verified signed import and rollback. It reported the index unavailable
before backfill and retained the independent observation and local correction
after backfill and rollback. The same isolated application rejected anonymous
catalog, selection recovery, job, evidence, publication and history reads with
401. A subsequent small run used a one-CPU, 512 MiB application container; it
does not establish large-scale throughput or a measured memory peak.

The retained synthetic snapshot and bound withdrawal were signed with a fresh
in-memory test key by an isolated SQLite sender and verified by a separately
installed temporary MariaDB/Redis recipient. The retained sender and receiver
scripts reproduce signed import, reimport, wrong base, altered content, skipped
delta and rollback preserving local correction and independent evidence. Root
will provision any needed UAT recipient; the permanent Dev database is untouched.
