# Phase 92 initial inventory

The current catalog model stores generation-scoped entries, external identifiers
and localized texts. Entry indexes cover generation/catalog identity and platform;
identifier lookup covers namespace/value/platform and localized texts have a
unique entry/field/locale index. These are insufficient evidence for all requested
combined filters or late-page plans: examine actual database EXPLAIN and add only
indexes justified by representative query shapes.

Drafts currently target a single local ROM or component and fields store value,
locale, provenance and rights confirmation. Current protected curation routes create
and update one draft, list its proposals, and export it. They do not currently
expose a paginated contribution queue, field revision, review event history or
conflict queue. Avoid representing absent status, timestamp or conflict severity
as measured facts; define and persist explicit contracts first.

All catalog models inherit created_at and updated_at from models/base.py. Those
timestamps date row creation and latest modification, not a review event history.
Active generations are scoped by release namespace, not globally unique; queries
and aggregates must specify the namespace and the concrete generation. Existing
entry revisions are generation-local. Draft fields have no corresponding revision.

The Intelligence Center already has actor-bound selection, permission snapshots,
revision checks, exclusions and an asynchronous selection worker. Its selected
items are specifically tied to intelligence review cases and ROM permissions;
they cannot be reused as community items without an explicit domain adapter and
separate authority contract. Inspect its bounded worker and recovery patterns when
designing the later community operation rather than treating review reservation
as editorial approval.

The generation evidence endpoint supports review and an individual withdrawal
export. Existing package import, generation activation and rollback must remain the
sole authority for those operations. Read access to curation remains gated by
METADATA_CATALOG_CURATION_ENABLED and existing scopes; ordinary installation import
must continue to work. The current locale rows preserve variant and provenance;
UI language fallback must never be counted as a stored translation.

This inventory covers the first planning tranche only. It is not a performance
measurement, complete contract review, or verification of the requested feature.

## Initial isolated search measurement

An in-memory SQLite fixture of 220 catalog entries was queried through the new
search handler, using an active generation and platform filter. Pages of 50 and
100 each initially issued two SQL statements, including generation lookup, and
both exposed a next cursor. After adding bounded per-page identifier and description
counts, the same fixture issued four statements for either page size. This is a
small local query-count observation, not a query-plan,
CPU/RAM, MariaDB, PostgreSQL, late-page or large-scale measurement. The ORM emitted
existing relationship overlap warnings during fixture initialization.
The current partial search endpoint and generated response types passed targeted
Trunk checks and frontend typecheck/build; build emitted existing CSS and dependency
warnings. No test suite or browser was run. Search still lacks the requested
complete list behavior; the subsequently added coverage projection requires its
remaining checks and integration, so Plan 01 is not complete.

The coverage worker processed 260 synthetic SQLite entries in two batches of at
most 250 and published one platform row. The isolated run took 0.0119 seconds
wall time and 0.0115 seconds CPU; peak RSS increased by 724 KiB and 18 statements
were observed including fixture result reads. These figures characterize only that
small in-memory run. On an empty SQLite schema, EXPLAIN initially chose the
generation/catalog index and a temporary ordering tree for the batch query. After
adding `(generation_id, state, id)`, it chose that index with an ID range and no
temporary ordering tree. Database-specific plans and representative volumes are
still unmeasured.

The initial conflict query covers stored conflicted Community evidence only. On
an empty SQLite schema, EXPLAIN selected the new covering index on generation,
state, creation time and ID. It is not evidence for provider-ID conflict detection,
impact analysis, other databases or representative cardinality.

## Editorial read and revision observation

A separate in-memory SQLite fixture with 220 synthetic title fields returned two
successive descending pages of 50 with two SQL statements in total, in 0.0097 s
wall time. The process peak RSS was 136948 KiB, including Python and ORM startup;
this is not a per-query memory measurement. The first IDs were 220 and 170. A
write without an expected revision to an existing field returned
`catalog_revision_changed`; a matching revision advanced from 1 to 2. This was an
isolated direct-handler observation, not a database portability, concurrency,
large-scale or end-to-end result. Targeted Trunk and frontend typecheck passed.
The conflict list and full editorial contract remain incomplete.

A disposable MariaDB 11 container with 220 synthetic contributions was used for
the same two descending pages. The late-page EXPLAIN selected a primary-key range
for fields and unique-key or primary-key joins for draft, title, component, ROM and
platform. Two pages used two SQL statements and took 0.0104 s wall time; total
process peak RSS was 137508 KiB, including Python startup. The isolated schema used
the ORM tables, with the existing draft FK-column CHECK omitted as migration 0169
does for MariaDB. Foreign-key enforcement was disabled for synthetic target IDs.
The container was removed. This is not evidence for filtered title search, real
cardinalities, concurrent load, migration compatibility or other databases.

The single-contribution comparison was exercised against a small isolated SQLite
fixture with an active generation. It returned the active title and the revised
private title separately. The endpoint deliberately withholds raw identifier and
learning-evidence values; individual conflict review and evidence-specific detail
remain unimplemented. The new OpenAPI model was regenerated from the application
schema. This observation is not verification of the complete editorial workflow.

A subsequent small SQLite observation loaded five synthetic provider references
in two pages of two, using the returned cursor for the second page. Both reference
and text pagination share the active-generation lookup. This does not establish a
representative provider-filter query plan or end-to-end interface behavior.

For identifier and text detail pagination, SQLite EXPLAIN initially selected the
existing entry-prefixed unique indexes and a temporary ordering B-tree. With the
new `(entry_id, id)` indexes it selected an entry-and-ID range and no temporary
sort in the same small fixture. MariaDB and PostgreSQL plans for these indexes
have not yet been measured; migration behavior remains to be verified.

A three-entry SQLite observation distinguished one NULL platform, one empty
platform key and one ordinary platform: the respective NULL and empty filters
returned one each, and the unfiltered query returned all three. UI navigation
from the coverage matrix is not implemented yet.

For 220 SQLite draft fields with an identical synthetic creation timestamp, two
newest-first pages started at IDs 220 and 170. The unfiltered date-order EXPLAIN
initially showed a table scan and temporary ordering tree; after adding the
`(created_at, id)` index it scanned that covering index without a temporary sort.
This does not prove a bounded seek for combined filters or establish a MariaDB or
PostgreSQL plan. The generated contribution model includes the creation time.

The field-event schema now retains namespace, catalog identity, field and locale
and uses `SET NULL` for a deleted field reference. An isolated SQLite observation
with foreign keys enabled retained the event and cleared its field reference after
deleting a synthetic field. The per-field history route cannot retrieve such an
event once the field is gone; a separate durable-history access path remains open.
MariaDB/PostgreSQL migration and deletion behavior still require inspection.

A disposable MariaDB 11 fixture contained 260 entries, one provider identifier
per entry and English descriptions for two thirds. A combined substring, provider
and locale-presence search made four SQL statements for both 50 and 100 row pages;
a later page returned 73 rows with four statements and an exact identifier query
returned one row with four statements. Initial EXPLAIN showed a loose scan of the
identifier index and `Using filesort`. Adding `(namespace, entry_id)` changed the
small-fixture plan to a provider-index lookup with loose scan and no reported
filesort. The second measured 100-row query took 0.0054 s wall and 0.0035 s CPU;
process peak RSS was 137296 KiB including imports. First-query timings included
initialization and are not comparable. Foreign-key checks were disabled for this
synthetic schema. The container was removed. This does not establish bounded
substring search, high-cardinality performance, concurrent behavior, PostgreSQL
plans, or migration compatibility. Title substring matching can still examine a
large portion of a generation and needs further scalability work.

An isolated SQLite example additionally filtered catalog entries by the existence
of draft fields with a selected review status. Multiple matching fields for the
same identity did not duplicate catalog rows. A field status is not a review of the
whole catalog identity.

Migrations 0177 and 0178 were applied and reversed in disposable MariaDB 11 and
PostgreSQL 16 containers using Alembic operations against minimal synthetic base
schemas. On each database, upgrade created the three intended tables, and downgrade
removed them and the added field-revision column. Both containers were removed.
This checks DDL compatibility on the minimal schema, not the full historical
migration chain, real catalog data, lock duration or high-volume index builds.

The protected identity-history read now pages retained event metadata by
namespace, catalog identity and event ID, including when the original draft field
was deleted. A small SQLite observation retrieved the retained title event after
deleting its field. Earlier private field values remain excluded from this read.

After adding the provider-entry and retained-event-history indexes, the same
minimal Alembic upgrade/downgrade observations succeeded again on disposable
MariaDB 11 and PostgreSQL 16; both containers were removed. No existing stack,
volume or database was used.

The candidate title index is now partially implemented. It normalizes titles
with NFKC and casefold, builds distinct binary one-, two- and three-codepoint
keys in transactions capped at 5000 keys and 100 entries, and stores its current
entry and offset for resumption. A nonempty query requires a ready index. Title
and exact provider-ID branches each fetch at most the requested page plus one,
then merge by entry ID. Empty-query pages retain the prior bounded path.

On disposable MariaDB 11 and PostgreSQL 16 databases, 265 synthetic titles
produced 13205 gram rows in three build batches. MariaDB build time was 0.1791 s
wall, 0.1060 s CPU, process peak RSS 145852 KiB; PostgreSQL was 0.7964 s wall,
0.3888 s CPU, peak RSS 154864 KiB. Both figures include the Python process and
are not representative scale budgets. For combined title, provider and locale
filters, pages of 50 and 100 and a later page each issued six statements; an
exact provider-ID match issued seven. PostgreSQL chose an index-only gram lookup;
MariaDB chose its provider-entry index followed by gram lookup. Separate small
observations covered one- and two-character searches, Japanese text, fullwidth
characters, casefold expansion and two pages. Migration 0179 upgraded and
reversed on minimal schemas in both temporary databases. Both containers were
removed. These observations do not prove the 100000/500000 targets, concurrency,
full migration-chain compatibility, retained job recovery, or complete UI flows.

Both projection workers now pause after observing that their generation is no
longer active; scheduling after rollback resumes a paused build. In a small
SQLite observation with the gram batch reduced to 30, retirement preserved a
partial entry at offset 30 and reactivation resumed to five completed titles.
This observation does not cover concurrent process failure or real queue delivery.

A namespace-scoped contribution provider projection is now being built in batches
of 20 locked fields. New field writes replace their labels in the same transaction;
provider values come only from explicit provenance or structured identifier and
evidence fields, with `screenscraper` canonicalized to `ss`. Filtering rejects an
incomplete projection rather than returning an incomplete result. In a 45-field
SQLite fixture, three batches created 90 labels, a 20-row filtered page used one
to two SQL statements depending on the identity-map cache, and editing the first
field removed its old label. Three build transactions used 7, 6 and 6 statements;
0.0172 s wall and CPU and 136960 KiB process peak RSS include Python startup.
Migration 0180 and its predecessors upgraded and reversed on minimal disposable
MariaDB 11 and PostgreSQL 16 schemas. These observations do not establish behavior
under concurrent editors, failure recovery or realistic scale.

A separate generation-scoped candidate projection now groups provider references
by normalized provider, exact ID and explicit platform, and also groups distinct
IDs per catalog identity/provider/platform. Duplicate contexts for the same member
are deduplicated. Candidates remain unreviewed until an individual revision-bound
assessment and do not mutate the catalog. A separate bounded API pages groups and
members and records assessments. Impact analysis and corrective publication are
not implemented.

A small MariaDB 11/PostgreSQL 16 fixture with 206 synthetic references produced
three candidate groups, including alias-normalized and duplicate-context examples.
After initial fixture work, the two full 100-reference build batches each issued
nine SQL statements. Two list pages used six statements; individual detail and
assessment were exercised separately. Including setup in the process, the
MariaDB run was 0.1026 s wall, 0.0708 s CPU and 140996 KiB peak RSS; PostgreSQL
was 0.1685 s wall, 0.0950 s CPU and 150792 KiB peak RSS. Migration 0181 upgraded
and reversed on minimal schemas in both disposable databases, which were removed.
This is not concurrency, high-cardinality, or end-to-end UAT evidence.

The combined conflict inventory now merges independently limited evidence and
identity queries by timestamp, source and source-local identity. A synthetic set
with three conflicts from each source and identical timestamps was paged in both
directions on SQLite, MariaDB 11 and PostgreSQL 16: three pages of two returned
six distinct rows using twelve SQL statements in total. Candidate timestamps
record when a second distinct member was detected, not the original conflict date.
The updated 0181 migration upgraded and reversed on minimal MariaDB and PostgreSQL
schemas. Temporary containers were removed. Risk remains explicitly unknown; the
fixture does not validate impact calculations or production-scale latency.

New drafts now reuse an accepted local link to an identity in the selected
namespace. If another target already has a draft for that identity, creation is
rejected rather than merging private contexts. Existing drafts are unchanged.
Comparison availability requires a real active catalog value; an absent value
does not establish a conflict. Targeted Trunk formatting and checks passed for
the two affected handlers and architecture documentation. Concurrent creation
and the complete end-to-end editorial workflow remain unverified.

Explicit description conflicts now require a real differing catalog value, an
actor, reason and expected field revision; resolving them preserves the recorded
history and never changes catalog data. A subsequent edit leaves the conflict
blocked. The overview includes their comparison generation even after activation
changes. In an isolated SQLite example, marking and resolving advanced revisions
from 1 to 2 to 3 and retained two events. Three records for each of the evidence,
identity and contribution sources with tied timestamps yielded nine distinct
items over five two-item pages in each direction, using 25 SQL statements per
direction. Migrations 0177 through 0182 upgraded and reversed on minimal disposable
MariaDB 11 and PostgreSQL 16 schemas; both containers were removed. Concurrent
review, recovery and realistic scale remain unverified.

In a further 220-field SQLite fixture, the namespace provider projection built
440 labels in eleven 20-field batches. Provider-filtered pages of 50 and 100
each used two SQL statements, including projection-state lookup. Process peak
RSS was 138156 KiB including startup, with 0.0440 s wall for the build. This is
not a concurrency, query-plan or large-scale guarantee. After separating the
contribution router, the 24 protected curation path contracts in the generated
OpenAPI schema were unchanged. Targeted Trunk, frontend typecheck and production
build passed; the build reported existing CSS and dependency warnings.

The in-progress editorial selection stores catalog or contribution membership
server-side in batches of 100, with actor, credential, namespace, generation,
filter, revision and exclusions. Preview re-reads a repeatable snapshot in
bounded pages and retains no private values in its ten samples. In disposable
MariaDB 11 and PostgreSQL 16 fixtures with 1030 synthetic fields, building and
checking a filtered selection took 22 batches; two exclusions left 1028 eligible
records, and an explicit two-entry catalog selection also produced a preview.
Changing a selected field revision caused a subsequent preview to become stale.
The complete observation took 0.3385 s wall / 0.2295 s CPU / 141232 KiB process
peak RSS on MariaDB and 0.3989 s / 0.2081 s / 151400 KiB on PostgreSQL, including
Python initialization. This crosses the preview's 1000-record progress boundary,
but does not establish concurrent-write behavior, queue crash recovery or scale
at 100000/500000. Temporary containers were removed. Migration 0183 was upgraded
and reversed in minimal disposable schemas. Conflict selection and confirmed
execution remain open and no phase verification is claimed.

The in-progress selection now also supports the bounded conflict overview. Source
keys distinguish recorded evidence, identity candidates and explicit description
conflicts. Individual and filtered selections reuse the same overview predicates;
conflict decisions remain individual. In disposable MariaDB and PostgreSQL fixtures
with three records of each source, a filtered selection held nine items, one
exclusion left eight in the preview, and an explicit selection spanning all three
sources previewed three. Both temporary containers were removed. This is a small
functional observation, not a proof of concurrent updates, full-scale query cost,
queue failure recovery or the later execution and reversal workflow.

## Plan 05 job execution observations

With 230 synthetic fields, both MariaDB 11 and PostgreSQL 16 returned the same
job for repeated confirmation and processed 227 assignments, two exclusions and
one changed-source conflict. Guarded undo preserved one independently revised
task; changing a selected source before execution stopped another job with zero
applications. Migration 0184 was upgraded and downgraded on both disposable
engines. Scoped Trunk, frontend typecheck and build passed. The observations do
not establish concurrent-writer safety, real worker crash recovery or the cost
of long repeatable-read previews. Large-scale runs remain separately gated.

## Plan 06 initial lifecycle inventory

`CatalogCommunityEvidence` belongs to an immutable generation and links to one
portable identity; raw `original_context` and provenance must not be exposed as
private source context. Existing active-generation retractions are checked by
package-local and semantic independence keys; later retired withdrawals remain
effective after rollback. `activate_generation` and
`MetadataCatalogHandler._select_active_generation` each advance the namespace
projection version; learning merge consumes generation and lifecycle versions.
`CatalogLocalLink` and curation drafts are separate local records, and neither
is proof of a downstream installation's use of a package. Counts beyond stored,
indexed relations must remain unknown. A withdrawal review cannot mutate an
immutable signed generation or make a recipient change until an appropriate
signed package is imported and activated there. Direct local changes and possible
future effects therefore need distinct outputs and separate revision checks.

Plan 06 started with a bounded, protected conflict-facts read: it resolves one
active evidence conflict, identity group or contribution conflict to its
recorded generation and revision, omits raw evidence context and explicitly
marks downstream reach unknown. A small disposable SQLite fixture observed all
three source types. This is only the first fact endpoint: impact analysis,
withdrawal handling and its interface are not yet implemented or verified.
The fact read now reports whether an accepted local association exists for a
single recorded catalog identity; it is only a possible dependency and is null
for a group without one identity. A composite namespace/identity/state index
supports the bounded existence lookup. Disposable SQLite observations covered
present, absent and unknown results. Migration 0185 upgraded and downgraded with
0177–0184 on isolated MariaDB 11 and PostgreSQL 16; query-plan and large-data
measurements for this index remain outstanding.
With 2000 synthetic local-link rows and fresh statistics, EXPLAIN selected the
new identity index for the bounded existence query on both MariaDB 11 and
PostgreSQL 16. This is a small query-plan observation, not a scale or concurrency
claim.
Existing publisher primitives include a local withdrawal delta export for one
active evidence key; it does not activate a generation. The legacy
`list_generation_community_evidence` returns all rows without pagination and
includes an original title, so it must not be reused as the new bounded public
editorial list. The new lifecycle must provide its own safe paginated contract
and revision-bound review before reusing withdrawal/export operations.

A paged group analysis was observed directly against disposable MariaDB 11 and
PostgreSQL 16 databases. For 230 synthetic member identities it reported one
possible accepted local link and returned stale after a group revision change.
With 2000 synthetic identities, the member scan selected the composite index on
both databases; elapsed times were about 0.046 s and 0.055 s respectively, with
process peak RSS about 146 MiB and 156 MiB. PostgreSQL preferred a sequential
scan with the smaller 230-row sample. These measurements exclude queue transport,
concurrent writes and large datasets. Snapshot time is returned explicitly;
local links can change after the snapshot. Queue recovery and full withdrawal
lifecycle remain to be verified.
An isolated Redis 7 and synchronous RQ execution also returned the calculated
result for a synthetic identity group; this checks queue serialization and
result retrieval, not crash recovery or real worker concurrency. The frontend
conflict view exposes the snapshot count without transferring membership IDs.
Trunk, locale parity/order, frontend typecheck and build passed after this UI.
A disposable SQLite lifecycle observation used two independent synthetic
community records and one accepted local association. Selecting a generation
with one semantic withdrawal changed the suggestion count from two to one and
the projection version from zero to one; selecting the prior generation again
kept the withdrawal effective, retained the independent record and local link,
and advanced the version to two. This exercises the existing activation and
rollback functions, not the separate recipient import or local manual-metadata
storage. The read-only withdrawal preview and its settings entry performed no
mutation. Frontend typecheck, build, scoped Trunk and locale parity passed.
Counting SQL statements around target validation, paged group analysis and final
revalidation gave 16 statements for 230 identities and 50 for 2000 identities on
both engines. The increase follows two queries per 100-identity page rather than
one lookup per member. These numbers are isolated observations, not production
or concurrency measurements.

## Plan 07 evidence index and decisions in progress

An isolated MariaDB 11 / PostgreSQL 16 observation indexed 230 synthetic
imported evidence rows in three bounded batches and read five pages with 15 SQL
statements, 230 distinct IDs and no original-context title in the response.
Repeated records from two upstream observations yielded two recorded independent
sources; a separate malformed-provenance group reported an unknown source. An
individual approval created one review event without changing the evidence row
count or the community projection version, and stale review revisions and
unknown provenance were rejected. This confirms only these small examples;
withdrawal history, publishing, concurrency and large data remain open.
The later provenance/validity version used 232 rows, including equivalent `ss`
and `screenscraper` records; both dialects grouped the latter as one recorded
independent source. Five pages used 20 SQL statements after adding a per-page
release trust lookup. Unknown validity was filterable, an approved review was
filterable, and changing filters invalidated an existing cursor. A locally
recorded semantic withdrawal appeared in the bounded same-namespace key history;
other namespaces and recipient reach remain unknown.
In the 232-row fixture, EXPLAIN selected the composite source filter index on
MariaDB and a primary-key index scan on PostgreSQL. These are actual selected
plan nodes, not merely candidate indices; the optimizer may choose differently
for other data distributions and the separately gated scale runs.
The final 232-row MariaDB/PostgreSQL examples also rejected approval when either
the validity string or the review reference was unavailable; an explicit
same-namespace withdrawal history returned one semantically validated record.
The migration upgraded and downgraded on both disposable engines. Counts are
per selected generation and do not establish effective training eligibility.
The history covers locally recorded declarations by exact namespace/key only;
cross-namespace and recipient reach are not known. No browser or test suite was
used. Concurrent updates, live worker interruption, larger runs and the full
publisher/receiver path remain unverified.

Additional conflict dependency observation: on disposable MariaDB and PostgreSQL,
230 synthetic identities with 230 stored catalog evidence rows, one accepted
local link and one linked scan-review case produced those recorded facts in
21 SQL statements including generation/revision checks. The scan case is only
a possible association, not proof that its scan used this evidence. Global
local-link and scan facts now require both administrator role and `roms.read` in
the current credential; other editors receive unknown. Migration 0188 upgraded
and downgraded on both engines. A type-based priority is sortable and explicitly
does not claim an assessed impact; all unavailable risk values remain unknown.
The evidence index now derives only explicitly represented categories: provider
reference, stored alternative title, region context and edition context. It
stores flags rather than the source text and leaves malformed or unrepresented
facts unknown. In the 232-row disposable fixtures, category filters returned
bounded pages on both databases (two alternative-title rows; region and provider
filters had further pages); no edition context was fabricated. The conflict
list additionally offers type-based review-priority ordering with explicit
unknown actual risk; a tied-date eight-record SQLite example paged without
repetition and rejected a cursor reused with a changed risk filter.

## Plan 08 contract inventory

The existing manifest has no base digest and delta import overlays whichever
namespace generation is active, so a new reviewed delta needs a signed optional
base-manifest digest and a guarded monotonic release sequence. Legacy manifests
must remain explicitly distinguishable; existing bytes cannot be retroactively
bound. The current delta materializer turns its complete base into a list and
`entry_input_from_database` scans generation evidence per entry, so it cannot be
used unchanged for a large base. New work must batch base reads and related rows,
keep delta inputs bounded and preserve the exact reviewed revisions. Official
verification already uses a deployment-trusted public key; the private signing
key stays outside ZA. Curation write scope alone does not establish publisher
identity when no explicit owner is configured.
