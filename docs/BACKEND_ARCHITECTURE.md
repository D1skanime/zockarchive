<!-- generated-by: gsd-doc-writer -->

# ZockArchive Backend Architecture

Sync session responses preserve stored error details while catalog visibility is
unrestricted. Under a restricted catalog policy, unbound session error text is
redacted in responses and sync error events, progress events omit the current
filename, and conflict events are suppressed because their strings lack a
verified ROM binding. These projections do not alter persisted sessions. The
push-pull file transfer paths still require a separate visibility and write-fence
audit before catalog suppression can be enabled.
Sync negotiation skips retained saves without a live ROM ID because its
operation contract requires a ROM ID; those saves remain available through
their authorized asset readers.

**Analysis Date:** 2026-10-15

## System Overview

```text
Browser/PWA -> Vue Router, v2 views, Pinia, Axios/Socket.IO adapters
           -> /api/* and /ws
FastAPI     -> middleware, auth/session/CSRF, thin routers, Socket.IO mounts
Handlers    -> database | metadata/providers | filesystem/storage | scan/tasks
Storage     -> SQLAlchemy/Alembic | provider APIs | read-only library | Redis/RQ
```

The backend owns catalog state and API shapes. The Vue frontend never accesses the database or library directly. Pydantic response schemas in backend/endpoints/responses/ generate frontend/src/**generated**/.

Collection membership mutations lock their candidate ROM owners in ascending
order before locking the collection and re-reading membership with a current
locking read. A changed owner set aborts the transaction. Handler-owned calls
retry that conflict at most twice with a new transaction; caller-owned sessions
must roll back and retry their complete unit of work. Relationship merges use
the same owner fence. Collection/user deletion cascades outside these handlers
and other catalog writers require separate coverage before correction can be
enabled.

Save, state and screenshot writes acquire the owning ROM transaction lock.
For existing assets, the database owner is rechecked after locking it together
with any proposed new owner; a concurrent owner change aborts the transaction.
Nullable owners remain supported. This does not make filesystem publication
atomic with the database or establish coverage for other media writers.

User and device deletion, save-device sync, backups and note deletion resolve
affected ROM owners before their cascade or relationship changes. They lock
owners in order and recheck the relationships; a changed owner aborts the
transaction rather than ending a caller-owned session.

Component manifest classification, metadata and local or owned-media mutations
take the parent ROM lock before resolving the component. Manual, placement and
provider-media mutations use the same ordering. A writer may still hold an
older database snapshot, so the lock alone is not fresh evidence for a future
catalog correction; the correction guard remains closed.

Catalog ROMs have independent file, user, collection, asset, component and media
relationships. List queries, direct ID access, downloads, collection covers and
statistics do not all share one visibility query. A ROM revision does not cover
all related writes, and the local owned-media writer lock only coordinates
cooperating processes on that host. Consequently neither is a cross-host catalog
transaction fence. A reversible catalog correction must cover every relevant
reader and writer, serialize relationship inserts as well as updates, and refuse
operations whose ownership or concurrency protection is not established. The
current catalog lifecycle deletion is not such a reversible correction.

`handler/database/catalog_source_fence.py` provides an additional
source-identity lock primitive. It hashes a logical platform/source key or a
physical storage-root/device/inode tuple into a persistent database lock row.
An outer READ COMMITTED transaction acquires identities in digest order and
holds them until commit or rollback, including when no ROM exists. Lock rows
are retained; the table therefore grows with distinct identities. New ROM
inserts and physical identity persistence/rebind acquire the relevant source
locks and recheck ownership; new ROM source conflicts are explicit. This does
not replace the platform, root, or local writer locks, or permit either catalog
coverage guard to open. Other writers remain uncovered. Writers must share the
contract, re-read current ownership after waiting, and acquire source identities
before ROM rows. Searched-cover edits reserve source identities before their
media and ROM mutations. If a concurrent removal already deleted the owner,
the later removal is a no-op; a changed surviving identity is still rejected.
Explicit unmatch with source changes uses the exclusive writer reservation needed
by its learning-evidence update.
The database contract remains unverified on MySQL and MariaDB.
Plain new ROM inserts without loaded relationships use a shared local writer
reservation and a shared platform lock, allowing independent inserts to run
concurrently while excluding existing exclusive writers. The reservation does
not permit upgrades. Other writers retain exclusive reservations; folder scan
scope and scan-operation locks still need their own concurrency coverage.

`handler/database/catalog_cleanup_intents.py` creates retained-catalog cleanup intents; the lifecycle handler owns the transaction and passes its session to the intent builder.

The collection, save and state endpoint facades register their route groups in
the original order. The corresponding `*_manage.py` modules own mutation routes;
`saves_read.py` owns save reads, while shared routers and `save_helpers.py` keep
request registration and save presentation consistent. `sync_payloads.py` owns
the synchronization request models. These modules retain the existing API and
permission boundaries.

`DBCollectionsHandler` composes smart-collection persistence and membership
refresh from `smart_collections_handler.py`. The legacy migration facade composes
detection, impact analysis, migration and rollback mixins; their shared value
types are in `legacy_migration_common.py`. The caller still owns each transaction
and the existing lock order remains in the migrated methods.
Collection membership loads apply the public ROM predicate; when it is
restricted, they refresh an already-loaded collection in the current session.
Virtual membership and related statistics retain records with missing ROM owners
while filtering existing owners. Virtual collection grouping applies catalog visibility before its membership
threshold. User exclusions filter resulting members afterward without changing
the group threshold.
Physical ROM readers remain unrestricted.

Filesystem naming values live in `base_constants.py`; `FSHandler` composes its
owned-file operations and the external read-only adapter from focused mixins.
`scan_media_recovery_inventory.py` discovers bounded terminal receipts and
`scan_media_references.py` traverses prior references for publication. Provider candidate filtering is isolated in
`scan_media_candidates.py`; publication still owns the fenced association.
Scan operation baseline statistics are scoped and merged by
`scan_operation_stats.py`, while the worker retains attempt ownership. Platform
inventory reporting lives with the socket inventory helpers. The isolated catalog
UAT inventory inspection is in `tools/za_catalog_source_uat_inventory.py`.

`handler/database/catalog_visibility.py` defines a dormant SQL visibility
boundary. List and detail readers apply the public predicate to ROMs and their
loaded sibling relationships; the list's separate sibling projection applies
it as well. Music track and facet queries apply the same predicate to their
ROM owner. Physical scan readers retain access to the underlying ROMs and
siblings. A restricted policy refreshes previously loaded relationships and
bypasses catalog sidecar caches. The predicate currently admits every ROM.
Other collections, assets, downloads and cached resources still require
complete coverage and verification. The suppression guard rejects activation;
it does not add a permission or change current catalog visibility.
The scope and remaining protection packages for the reader and cache work are
recorded in [Catalog reader protection handoff](CATALOG_READER_PROTECTION_HANDOFF.md).

The filter values, character index and ROM ID index share the
`filter_values:ver` generation. Their entries and key registry are versioned;
stores watch the generation to reject a fill from an older generation. A
restricted catalog policy bypasses both cache reads and writes. This does not
make invalidation transactional with database writes: invalidating before a
commit permits a concurrent reader to cache the old database view under the
new generation. Future suppression must establish and verify a post-commit
publication contract across participating writers before either guard opens.

The main-sibling user update locks platform scopes before its sorted ROM owners
and rechecks the current sibling view under row locks before changing user
relationships. A changed sibling set aborts the transaction. Siblings are
derived from ROM metadata, not independent association rows; cooperating ROM
creation and metadata writers take the same platform scope. Direct foreign SQL
that bypasses that scope is outside this serialization contract.

`handler/database/catalog_rom_fence.py` provides a dormant cooperating-writer
primitive. An active transaction with no pending ORM changes locks existing ROM
rows individually in ascending ID order using `FOR UPDATE NOWAIT`; locks last
until commit or rollback. Direct relation owners can be read, locked and
rechecked, including both endpoints and newly assigned owners. Indirect chains,
nullable owners, absent rows and uncovered writers require domain-specific
handling. A conflict or failure requires transaction rollback; bounded retries
must restart the entire transaction. The primitive permits READ COMMITTED only:
current locking reads of scalar columns after locking provide evidence, while ORM
identity-map objects and earlier snapshots are not evidence. MySQL, PostgreSQL
and MariaDB versions outside its declared range and other isolation levels are
rejected. MySQL remains unverified. The correction coverage guard always rejects
activation; individual locks do not protect against writers that ignore them.
Any future correction must explicitly invoke the coverage guards and establish
complete reader, writer, isolation and recovery coverage before replacing them.
Visibility of indirect resources and previously created download manifests must
be checked as well as direct ROM reads; source filesystem evidence is not an
atomic database snapshot. The required preview, confirmation and safe reversal
contract is documented in the catalog correction follow-up handoff.

Streaming sessions retain their Redis claim and ownership for control and safe
release. While the catalog is restricted, cached names in conflict and admin
responses are disclosed only after the ROM is found and is visible to the caller.
Missing ROMs and drain markers disclose no name. This read boundary does not
coordinate active emulator operations with a future catalog correction.

Scan file and component reconciliation, creation of a ROM user relation, and
creation of a ROM file with an explicit owner ID, and ROM note creation and
deletion with an explicit owner, and updates limited to note content fields acquire a blocking parent ROM lock before
reading or writing their dependent rows. They retain the caller's database isolation and transaction lifetime.
This serializes these entry points with a cooperating catalog transaction, but
an earlier snapshot, indirect writers, scan publication and multi-owner changes
still need separate coverage before correction can be enabled. File update and
deletion resolve the persisted owner, take ordered old/new ROM locks, and
recheck the file with a current locking read. A changed owner or pending ORM
changes raise a conflict for the caller to roll back; no nested handler commits
or retries its caller's transaction. Existing-ID file merges also recheck their old
owner after taking ordered old/new ROM locks; a supplied ID that is not found
is rejected. Descriptor identity rebind resolves a candidate ROM first, locks
it, and rechecks the descriptor identity under a current lock. The scan and
mapping scope of source publication still requires separate coordination. A folder-guarded scan
transaction obtains scan operation, platform, active storage roots and mapping
locks in that order before folder revalidation and ROM writes. Its transaction
owns those locks, and conflicting mapping revisions fail the scan. Other source
writers and previously established snapshots need separate coordination. Owned
folder-scan transactions set READ COMMITTED before their first statement; a
caller-owned transaction at a different isolation is rejected without changing
or ending it. Other application transactions retain their configured isolation.
Track metadata writes lock and recheck both file and track ownership before
mutation, and reject inconsistent or reassigned ownership. Catalog ROM merge,
update, removal and source identity mutations also lock their platform scopes
before ROM rows and recheck platform membership. Scan media batches acquire
platforms and all known ROM owners in order before reading media references.
Source identity persistence and rebind also lock the shared storage root before
the ROM and recheck its platform. This serializes identities across platforms
sharing that root. Platform deletion takes platform, active roots, mapping and
ROM locks before its existing cascade; missing-platform reconciliation locks
the selected platform scopes, rechecks their current values and locks ROMs.
Legacy migration rollback takes platform and active root scopes before its
mapping rows, then rechecks and locks its migration. First use locks mapping
before migration, matching mapped reads and avoiding an inverse lock order.
Newly acquired platform and root scopes must be ordered;
transaction completion releases their bookkeeping. New platform, root or
folder scan scopes cannot start inside a savepoint, where rollback could
release locks while leaving outer-session markers. Scopes acquired by the
outer transaction remain reusable inside nested work. Caller transactions must
follow the same order; unrelated entry points and already-held caller locks
still require explicit coverage.

Atomic owned file writes remove their staging file when an asynchronous upload is cancelled. Gallery uploads and deletes share the owned-writer reservation. Uploads preserve
prior image bytes in temporary storage for compensation before a confirmed
commit attempt. After a commit attempt, an error is reported as an unknown
outcome without blindly replacing the published image; crash recovery has no
persistent journal. Deletion checks
the screenshot owner before taking its ROM lock, commits the row deletion,
and then removes the owned image; failure after commit may leave an orphaned
image because this path has no persistent cleanup intent.

Music favorite track selection applies the public ROM predicate to each
selected file before permission and track checks. Internal file lookups retain
their physical default; missing and non-public tracks share the same error.

Component note mutations lock the explicitly supplied ROM before resolving the
component. New screenshots with an explicit ROM ID and missing-screenshot marking
also lock that ROM first. Existing screenshot updates, deletes and owner changes,
save and state writers, and indirect media and cleanup paths are not covered by
these locks. Parent-owned media helpers already lock their ROM, but filesystem
publication and other writers still need an independently verified contract.

## Component Responsibilities

| Component     | Responsibility                                                     | File                                                                                                                   |
| ------------- | ------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------- |
| Application   | FastAPI composition, middleware, routers, WebSocket mounts         | backend/main.py                                                                                                        |
| Scan pipeline | Filesystem scan, ROM/component reconciliation, provider enrichment | `scan_handler.py` facade; metadata facade plus discovery, provider lookup, application, persistence, and asset modules |

| API boundary | Request validation, scopes, delegation and serialization | backend/endpoints/ |
| Catalog aggregate | ROM identity, metadata, files, PC components, media, saves and states | backend/models/rom/ (compatibility exports at `models.rom`) |
| Storage boundary | External read-only versus ZockArchive-owned roots | backend/handler/filesystem/storage_composition.py, backend/handler/filesystem/storage_policy.py |
| Metadata | Provider clients, normalization, merge and priority | backend/handler/metadata/, backend/adapters/services/ |
| PC automation | Guarded unique decisions and review queue | backend/handler/metadata/pc_automation.py, backend/models/pc_automation.py |
| Frontend shell | Bootstrap, initial auth/config/heartbeat, themes and routes | frontend/src/main.ts, frontend/src/PGDP.vue |
| Frontend data | Pinia state and API/socket adapters | frontend/src/v2/data/adapters/legacy/, frontend/src/stores/ |

Folder structure classification is a separate, mapping-bound scan policy in
`scan_folder_classification.py`. It returns a collection, a single game, or an
uncertain result with a reason. It consumes platform-specific primary file
extensions and already classified child observations; callers retain authority
and must validate inventory freshness. Descriptor references are bounded and
opened through the mapping read capability. Incomplete, unsafe, mixed, or
conflicting evidence stays uncertain. Folder names do not determine region.
The scan capability also provides advisory Linux directory-cookie pages, bounded
to 256 entries and fenced by a directory signature. A changed or unreadable
listing invalidates the page. This signature does not establish descendant
freshness or authorize inventory reuse; callers must validate subtree evidence.
The private inventory checkpoint store binds opaque runs to an actor, mapping,
revision, scope and classifier version. Indexed work and observation rows support
bounded persistence and expiry cleanup. This storage alone does not inventory a
tree, prove freshness, or authorize missing-item reconciliation.

## Pattern Overview

**Overall:** Layered service architecture with a shared ROM aggregate and explicit storage capabilities. `models.rom` is a compatibility package: the `Rom`/`RomFile`/`RomComponent`/`RomOwnedMedia`/... ORM classes are split by responsibility into private submodules (`_shared`, `_file`, `_component`, `_owned_media`, `_social`, `_aggregate` plus `_aggregate_properties`, `_metadata`), each imported once via `models/rom/__init__.py` so every class keeps one definition and a stable import path. `_identity_events` registers source-key and immutable incarnation-token guards for ORM and bulk writes. `_aggregate_properties.RomPropertiesMixin` holds `Rom`'s derived properties/validators (not a mapped class itself); `_aggregate.Rom(RomPropertiesMixin, BaseModel)` keeps the columns/relationships. Cross-family relationships (e.g. `Rom.components`, `RomFile.rom`) resolve through the shared SQLAlchemy declarative registry by class name instead of eager imports, the same mechanism already used between `Rom` and `Save`/`Screenshot`/`State` in `models/assets.py`. `_aggregate` loads `RomFile`, `RomPropertiesMixin` and the identity listener registration, and `_metadata` loads `Rom` to build `METADATA_SOURCE_COLUMNS`; the package `__init__.py` loads them in that dependency order, with a `__getattr__` fallback kept for resilience to import-order changes.

**Key Characteristics:**

- Thin endpoints delegate to handlers and typed schemas.
- Rom is the catalog aggregate. Folder-backed downloads use neutral persisted
  component groups and immutable manifest members without making a console game
  a PC install.
- The external library is read-only. Generated/uploaded content uses classified owned roots.
- Raw provider metadata is retained and normalized into common fields and provider-qualified facets.
- New frontend behavior belongs in frontend/src/v2/; v1 paths are frozen.

## Layers

**Presentation:** backend/endpoints/ and backend/endpoints/sockets/ contain routers, schemas and realtime events. They depend on auth, database, metadata and filesystem handlers.

**Domain/application:** backend/handler/ contains database CRUD, metadata, filesystem, scan, sync, netplay and Redis handlers. It is used by endpoints and tasks.

**Persistence/integration:** backend/models/, backend/alembic/ and backend/adapters/services/ contain SQLAlchemy models, migrations, typed provider clients and provider types.

Phase 52 migration history is linear: `0149_folder_download_component_kind` precedes `0143_exact_catalog_exclusions`, which precedes `0144_rom_scan_version_transitions`. Existing deployments follow Alembic's normal revision graph without a destructive rewrite.

**Frontend:** frontend/src/v2/, frontend/src/plugins/router.ts and frontend/src/v2/data/adapters/legacy/ contain routes, feature components, stores, composables and API/socket adapters.

## Data Flow

### Optional Community Metadata Catalog

The metadata catalog has separate local and publisher authority. Official status
comes only from verification of received manifest bytes with a deployment-
configured public key, never from package claims or a local administrator. The
importer validates shards only after that manifest authentication and leaves an
active generation intact on rejection. Local releases cannot stage or activate
over an official namespace. Publisher curation is deployment-gated and may be
restricted to one configured authenticated username. Private signing keys never
enter the service; approved exports are signed outside ZA.

The metadata catalog is an optional local projection. Its developer-only UAT
fixture source lives under `backend/romm_test/metadata_catalog_dev`; it has two
small marker files for Cyberpunk 2077 and Phantom Liberty, not game content.
`backend/tools/seed_metadata_catalog_dev_fixture.py` copies those files only to
an explicit developer target and creates missing platform-scoped Steam IDs
without replacing existing records. It is never run by startup, migrations, or
a normal installation, and it never writes manual metadata or provider data.
Versioned Root-UAT packages live alongside those markers. The paired generator emits
validated snapshot, delta update, tombstone, and ambiguous-identifier inputs
with original fixture text for the protected operator workflow.

`backend/models/metadata_catalog.py` is an independent catalog persistence
family. It stores imported releases, staged/verified/active generations,
catalog entries, contextual identifiers, localized text, and explicit local
ROM-or-component links without changing `Rom.manual_metadata`, provider JSON,
files, downloads, or learning state. Schema-2 catalog generations additionally
store portable community identity links and declarative learning evidence. That
evidence is lower-priority suggestion data, never a local confirmation, model,
or mutable personal link. `handler/metadata_catalog/` owns strict
JSON/JSONL validation, configured-key Ed25519 verification, bounded batch
staging primitives, deterministic positive-list export, and catalog-aware
priority resolution. `endpoints/metadata_catalog.py` exposes protected,
path-free generation and asynchronous package-job status plus explicit
activation/rollback. Its curation-status route lets the client hide local
curation actions unless the deployment enables them, while draft previews
return each private field's provenance and publication-rights decision.
New drafts reuse an accepted local catalog link in the same namespace, enabling
comparison against that identity's active values. An identity already selected
for another draft is rejected rather than merging unrelated local contexts.
Existing drafts retain their original identities. A missing active value is
reported as an unavailable comparison, not as a conflict.
Draft field edits advance a per-field revision and retain an actor-attributed
event with the preceding value and rights state. Updates require the expected
revision and return a conflict when it is missing or stale. Creating a new field
accepts revision zero or an omitted revision for older clients. Editing a reviewed
field returns its editorial state to draft, except that an explicit conflict
remains blocked until an individual resolution is recorded.
Decision history is paginated by revision and exposes actor and action metadata,
not stored earlier private values. Pre-migration review history is unknown. Event
records retain the catalog identity and field snapshot when a draft field is
deleted. The identity-history endpoint remains available after deletion, while
the per-field history endpoint requires a surviving field.
The editorial contribution list reads existing private draft fields through one
bounded, cursor-paginated projection using `metadata_catalog_contribution_query.py`. Its filters are bound to the cursor, and its
title and platform are derived from the associated draft and local target. ID
ordering and creation-time ordering use the field ID as a tie-breaker and are
bound to the cursor. The protected contribution routes live in
`endpoints/metadata_catalog_contributions.py`, while catalog search and coverage
remain in `endpoints/metadata_catalog_editorial.py`. The
list reports the stored review status rather than inferring a review from rights.
Provider filtering uses explicit provider provenance and structured identifier
or evidence fields; it does not infer a provider from free text. New edits update
the derived labels transactionally. A resumable namespace build indexes historical
fields, and provider filtering remains unavailable until that build completes.
The protected single-field comparison returns the active generation and, for
title, kind, platform, aliases and descriptions, the current and proposed value.
Other field kinds have no raw comparison, and path-like provenance is excluded.
Individual review actions require the expected field revision and record the
actor and prior state. Approval of learning evidence validates its portable
schema without creating a training label. A proposed provider identifier requires a separate individual check of exactly
one portable ID against the ready active-generation identity index. The editor
sees bounded, paged existing group members and must record a reason. Approval
rechecks the generation, field revision and both group revisions under lock;
the decision and its checked references are retained in the review history.
It does not alter the active catalog or learning projection. A later publisher
must recheck the decision against the then-current base before including the ID.
The initial conflict list exposes only recorded conflicted Community evidence
from the active namespace and reports its unmeasured risk as unknown. It does
not claim to enumerate identity or provider-ID conflicts. A separate resumable
generation projection identifies provider IDs shared by different catalog
identities and identities with multiple provider IDs in the same provider and
platform. These are candidates, since legitimate context can explain them.
Members are paginated and each assessment is actor-attributed and revision-bound;
confirming or dismissing a candidate does not change catalog data or train a model.
Local evidence withdrawal and export are handled by `metadata_catalog_evidence_withdrawal.py`.
An editor may also mark a description as conflicted only when an active catalog
value for the same identity and locale exists and differs. The action and its
resolution require a reason and the expected field revision. Its comparison
generation remains visible after a generation change; resolving it does not
modify the catalog. The protected conflict overview merges bounded evidence,
identity and description pages with `metadata_catalog_conflict_cursor.py` by observation time with a source and identity
tie-breaker. The candidate timestamp
is the time the second distinct member was detected, not the historical time the
source conflict arose. Unknown risk remains unknown, and the complete overview
waits for the identity projection instead of silently omitting candidates.
An optional stable review-priority order ranks conflict types, not measured
harm. The qualitative potential category uses only confirmed identity conflict or a recorded description conflict against the active base; all other reach is unknown. The category does not assert that harm occurred.
Description and evidence conflicts link to their existing individual review
surfaces, where the recorded locale and value comparison remain available.
A protected conflict-facts read resolves one current conflict to its recorded
generation and source revision. It reports downstream reach as unknown and does
not expose raw evidence context. For one recorded catalog identity it also
checks whether an accepted local association exists through a composite index
only for administrators with full local visibility; for other authorized editors
it returns unknown rather than disclosing hidden local data;
this is a possible dependency, not proof that the conflict affects that local
item. For an identity group, a low-priority actor-bounded job scans distinct
members in pages of 100 and counts matching accepted local links in a consistent
snapshot. This global analysis is available only to administrators. It rechecks
generation and group revision before returning a result,
includes the snapshot time and treats these links as possible impacts only. It
counts stored catalog evidence linked to group identities and reports whether a
linked local game has a scan review case; that association does not prove the
scan used the evidence. The analysis requires the current credential's ROM read
scope;
recipient reach remains unknown. A separate read-only withdrawal preview binds
an active evidence key to its generation and revision, reports
unknown projection and recipient reach, and makes no immediate change. It does
not yet authorize a withdrawal or change any catalog or learning projection.
Community editorial selections bind one actor and credential, namespace, active
catalog generation, normalized filters and source revisions. Catalog entries,
contribution fields and conflict records have separate server-side membership
projections. Filter-wide membership and previews run in bounded pages; page-level
inclusion and exclusion requests are capped. A single durable selection can
contain at most 500,000 materialized members, including excluded members; a
larger filtered or explicit selection is rejected with an actionable limit state.
An unexecuted selection reset marks it expired rather than cascading up to the
entire limit in the request. A scheduled worker also expires unused ready,
failed or stale selections after seven days, and deletes at most 500 members
per transaction. It locks the selection and rechecks for jobs and publications;
those histories and active builders are retained. Cleanup resumes in later
transactions and may therefore take time for large selections. Each actor may
have at most five unlinked live selections and five awaiting cleanup; discarding
one live selection usually frees a slot immediately without unbounded backlog.
A protected bounded recovery list exposes only namespace,
target, state and count, never stored filters. Client credentials can recover
only their own selections; the owner's interactive session can recover all of
that owner's unlinked selections. Removing one requires explicit confirmation.
The preview rechecks membership and
revisions in a consistent database snapshot, exposes only bounded identity samples,
and never modifies catalog fields or creates training labels. Confirmation binds a
durable job to the exact preview attempt and selection revision. The worker repeats
snapshot validation, then locks source dependencies and checks permissions and
revisions in batches of at most 100. It records individual outcomes and creates
review reservations or translation tasks without changing catalog data. Repeated
confirmation returns the same job, and retries resume from committed cursors.
Undo withdraws only unchanged tasks created by that job; later edits are reported
as conflicts. Each undo batch checks the active generation under lock; after a
switch its remaining tasks are recorded as generation-changed without mutation.
When a running job becomes stale, bounded resumable batches record explicit skipped
outcomes for the unprocessed selection. Job history, bounded results and events remain available after the
operator leaves the selection, and a selection with job history cannot be deleted.
The repeatable-read preview can hold a long snapshot for a large selection; large
scale and concurrent-worker behaviour still require separate measurements.

The private draft export requires rights confirmation. For learning evidence it
also requires a separately confirmed public original context and an approved field
revision. It is not an official release. The protected publisher workflow binds
its unsigned artifact to checked revisions and current authority; signing remains
an external owner operation.
Community evidence administration has a separate resumable generation index.
It stores safe source, language and region labels and semantic independence keys,
not original titles or private contexts. Indexed category flags describe only
stored provider references, aliases and region/edition context; unsupported or
malformed category facts remain unknown. Indexed counts deduplicate recorded
active source observations per catalog identity, platform and normalized provider;
unknown
provenance makes the count unknown, and the count does not claim current training
effect. Stable cursor pages bind their filters, generation, projection and
validity observation time. Historical generation views are read-only. Individual
editorial decisions require current generation, evidence and decision revisions;
they create a separate audit event without changing imported evidence or training.
Key-matched local withdrawal history is paginated and identifies semantically
validated declarations; it does not claim cross-namespace or recipient coverage.
The protected editorial catalog search binds each page to the active generation
of the requested namespace. Its bounded cursor carries the filters and rejects
subsequent requests if the generation or filters changed. Provider identifiers
and exact stored description locales are filtered with existence queries, so they
do not duplicate catalog entries. The platform filter distinguishes a missing
platform, an empty platform key and no platform restriction. An optional editorial
status matches at least one associated draft field; it does not imply review of the
entire identity. It currently sorts by the stable entry ID in
either direction. Page-local identifier and description counts
are loaded in two grouped queries; detail paths page provider references and
localized text separately against the active generation. Coverage is prepared separately in bounded,
resumable low-priority batches per immutable generation and platform. Only a
completed snapshot is returned as current; its locale numerators count nonempty
stored descriptions without UI fallback, while its platform denominator counts
active entries. A generation switch schedules the corresponding snapshot on an
enabled editorial installation; an operator can retry an interrupted build.
Nonempty title searches require a completed generation-scoped title index. A
low-priority worker stores NFKC-casefolded titles and binary one-, two- and
three-character keys in bounded resumable batches. Title and exact provider-ID
matches are queried separately with page limits, then merged by entry ID. During
index preparation the search returns a conflict rather than scanning the entire
generation. The protected title-index status and preparation endpoints expose
progress and permit retry; a generation switch schedules both projections.
Both workers pause when their generation ceases to be active and retain their
transactional cursor for retry after a rollback.
The dedicated rollback path accepts a retired generation only after its stored
entry count still matches its immutable projection, then atomically retires the
current generation in that namespace without touching local links.
The catalog evidence resolver exposes only read-only active-generation,
platform/provider-qualified suggestions and its `(generation_id,
community_projection_version, validity_boundary)` cache token. Validity uses
canonical UTC timestamps and advances the token at the next window boundary;
retractions and conflicts are filtered before scan code can use them. The
portable DTO permits a `retracted_evidence_key` only for a tombstoned record,
so an inert conflict annotation cannot enter the catalog. A
withdrawal also suppresses an upstream-identical active copy in another
package namespace, even if the withdrawal is imported first. A valid later
withdrawal in the same namespace also remains effective when an older complete
generation is activated or rolled back, while unrelated retired packages stay
outside that projection. The shared namespace
policy retains catalog provenance such as `screenscraper` but
normalizes it to the scan key `ss`, rejecting names with no scan consumer.
Personal learning evidence remains outside the catalog tables and has precedence
only for a conflicting provider-qualified normalized source context.
Package content is staged below the owned temporary root
for the low-priority RQ worker; a worker failure leaves the active generation
unchanged. See
`docs/METADATA_CATALOG.md` for trust, operating and data-boundary details.

For an unassigned scan candidate, the same catalog boundary can additionally
project one Community exact reference. The projection is active-generation,
read-only, and tied to the same generation, projection-version, and validity
token. It is considered only after personal exact links and exact hash authority.
It requires one corroborated catalog identity and one platform-qualified,
supported provider ID per provider namespace, with the complete protected source
context agreeing on region, edition, serial, sequel, and language. Legacy
packed context titles use the same bounded grammar as scan filenames; explicit
protected facts must still agree. A changed token, revoked, conflicting,
ambiguous, unsupported, or context-mismatched record remains an attributable
open decision. Community provenance is never a personal confirmation or a
direct ROM assignment.

`ScanDecisionResolver` is the sole decision boundary. It passes an eligible
Community target to the existing enabled provider-by-ID path, whose response
must still confirm the requested provider ID and platform before normal
metadata application and unique catalog linking can occur. A disabled provider,
provider error, mismatch, or forbidden response remains an explicit open or
failed provider outcome and does not fall back to an unvalidated identity
claim. The existing owned-media inventory and publication path remains the
only media owner: it applies its request limits, role selection, suppression,
duplicate, capacity, and selection rules, preserving manual, protected, and
deliberately cleared media. Community references contain neither media bytes
nor authority to bypass those rules.
`DetailedRomSchema.from_orm_with_request()` is the catalog's canonical read
projection: it resolves accepted ROM and existing-component links independently
against the active generation, then reports effective description provenance,
the bounded localized catalog description map, and locale without changing ROM
or provider fields. The conservative component scan lookup requires an exact
component identifier and compatible entry kind. It keeps a valid UI locale for
catalog text rather than applying a provider-language mapping. The response
also returns each bounded persisted local link decision, including a rejection,
so the UI can keep an explicit decision visible without revealing package data.
Generation status includes bounded release provenance so an administrator can
distinguish local from official data before activation.

### Primary Request Path

1. frontend/src/plugins/router.ts loads a route and hydrates currentRom through the ROM API.
2. Axios sends /api/* with CSRF headers. backend/main.py applies CORS, upload limits, CSRF, authentication and Redis sessions.
3. A router validates the request and Scope, then calls a database, metadata or filesystem handler.
4. Handlers use SQLAlchemy, typed providers and explicit storage capabilities. Pydantic schemas form the response.
5. Pinia updates the view. Scan, sync, activity and logs use Socket.IO at /ws; netplay uses /netplay.

### Library Scan and PC Enrichment

1. backend/tasks/scheduled/scan_library.py or scan endpoints create bounded mapped commands.
2. `backend/handler/scan_handler.py` is the stable import facade for the scan pipeline. `scan_metadata_pipeline.py` only coordinates one scan lifecycle; `scan_metadata_discovery.py` owns platform, firmware, and PC discovery, provider lookups are grouped in `scan_metadata_primary_providers.py` and `scan_metadata_secondary_providers.py`, and application/persistence live in `scan_metadata_application.py` and `scan_metadata_finalize.py`. The pipeline reads the external root, hashes files, persists Rom/RomFile, and reconciles PC layouts defined in backend/handler/filesystem/roms_handler.py. Every mapped scan uses its logical mapped path plus filename as the catalog identity. The existing direct-mapping exact-relative-suffix recovery remains separate from nested-directory proof recovery.
3. RomComponent represents base, update, DLC, hotfix, language pack, extra,
   unresolved, or neutral folder entries. RomComponentManifestMember retains
   relative path, size, SHA-256 and missing-from-filesystem state.
4. pc_steam_enrichment.py resolves guarded Steam patches; pc_match_handler.py collects reviewable candidates.
5. pc_automation.py applies only unique guarded matches. Ambiguity or protected/manual targets enter pc_automation_queue.
6. `handler/filesystem/disc_grouping.py` emits one canonical Disc-1 scan entry
   only for complete same-base, same-extension, consecutive Dreamcast archive
   sets. `FSRomsHandler` expands its `grouped_source_files` into the one
   catalog ROM's individual `RomFile` rows. A later Disc 2 causes that existing
   Disc-1 entry to reconcile its inventory, while the earlier Disc-2 catalog
   row remains an honestly missing historical record rather than being merged.

`FSRomsHandler` remains the public import, singleton, and monkeypatch seam for
ROM scan evidence. Its internal `roms_handler_scan_evidence.py` leaf owns the
descriptor `STAT` and bounded PS3 read implementations. For a PS3 folder,
`FSRomsHandler.read_ps3_param_sfo()` reads the optional
`PS3_GAME/PARAM.SFO` only through the authorized read capability's descriptor
stream with `binary_file().read(64 * 1024 + 1)`. A missing target contributes no
SFO evidence and normal filename, title-ID, and metadata fallback continues.
Permission, mapping revision, root, policy, and safety failures keep their typed
failure meaning and do not become optional absence.

ScreenScraper hash lookup consumes these immutable `RomFile` facts before a
text search. The main-file policy keeps the existing top-level rule for all
unmapped platforms. It additionally permits only direct child cartridge files
with configured extensions for the Game Boy, Game Boy Color, and Game Boy
Advance source-folder layouts. Candidate order is deterministic: a direct
source file, checksum completeness, then relative path. It never picks the
largest nested file, recurses into a child directory, or treats manuals and
soundtracks as a ROM. At most four candidates are sent sequentially; a
ScreenScraper `notgame` response is terminal utility, homebrew, or non-game
evidence and does not fall through to a title or BIOS identity. The reported
GB mappings remain UAT evidence only, not fixtures, a metadata backup, or a
promise that provider observations have been independently confirmed.

`ss_media` owns only extraction and its media TypedDict. Identity mapping and
ScreenScraper result types belong to `ss_metadata_mapping`; legacy imports from
the media module resolve those mapping symbols lazily so collection order cannot
create a runtime import cycle.

Mapped nested-directory recovery uses an internal source identity, never a public
path or provider identifier. `FSRomsHandler.get_roms()` captures every ordinary
mapped nested directory through the shared authorized descriptor `STAT` seam, and
collection children use that same seam. Before persistence, the completed scan
reopens the exact mapping-relative directory at the active mapping boundary and
requires the same directory and `{storage_root_id, device, inode}` fact. A
missing, denied, stale, unsafe, or unreachable child is never inferred as a
source identity. Only a fully successful scan persists the trusted fact against
its final `Rom` row. A
mapped nested entry begins with `mapping_nested_proof_state = "unproven"` and
becomes `descriptor_rebound` only after a unique persisted same-root descriptor
rebind. While unproven, it cannot use CRC, MD5, SHA1 missing-ROM lookup or
retained-identity hash reconnect fallbacks. A successful direct-mapping suffix
recovery is separately marked `direct_suffix_rebound`; non-mapped or flat scans
remain `not_applicable` and retain their existing behavior.

Source-identity lookup and the missing-owner location update share one locked
transaction, which rechecks the descriptor record and missing owner before the
location changes. Lookup is confined to the trusted storage root and can rebind
only one missing owner. Unavailable, conflicting, non-unique, or historical
identity is a non-destructive no-op. An identical copy has its own source identity and remains
an active physical variant. Consequently, absent, conflicting, or non-unique
historical identity, including 7068 and 7069, remains non-destructive: 7069 is the
active physical variant and 7068 is missing history. A bounded content proof is
not sufficient for Dev recovery unless it merely supplements previously stored
unique source identity, because equal content can describe independent copies.

After a ROM has been merged into the catalog, its completion fence remains active
through optional media publication and PC enrichment. A selected collection child
therefore retires its parent even when later non-critical work fails, while the
original scan error remains visible to the operation. A rejected scan attempt,
source evidence, or catalog fence instead stops completion: stale authority must
not retire a parent or write a successful checkpoint.

An inventoried folder scan locks its logical identity and observed and stored
directory identities before each participating transaction locks ROMs. Its
candidate retains the last committed incarnation, source and ROM column values;
after a wait, a changed owner or loaded value rejects the transaction even when
the database timestamp has coarse precision. Rolled-back scan
changes do not advance this evidence. Collection finalization also reserves the
parent source before locking either ROM. Catalog removal reserves its source
identities before deleting the owner; media publication without a folder guard
reserves all participating owner sources before their ROM rows. Existing broad platform, root, mapping and
scan-operation locks still limit independent progress; this does not establish
complete correction coverage or open the catalog correction guards.
Folder admission and first-use checks can join an already held shared local writer
reservation. Their standalone transactions retain their existing exclusive
reservation and their database mapping and inventory locks.

Scan-operation reads remain protected by the existing task scope and operation ownership checks. The operation projection exposes a compact, data-minimized snapshot for lifecycle polling and accepts an explicit validated result query only when the client opens the explorer. Every list, matching count, platform option, and actionable sample is scoped to the operation's current attempt; the result query uses bounded pagination, normalized name search, numeric platform filtering, and an allow-listed outcome filter. Projection-only inventory, provider-execution, decision-attribution, and media-publication facts stay in the item checkpoint rather than ORM columns. The snapshot never exposes host paths, raw worker checkpoints, or provider exception text. This lets the frontend show authoritative progress and a compact actionable summary without preloading an operation's rows.

The singleton execution slot remains owned until lifecycle reconciliation has
proved that the previous attempt can no longer write. Recovery requires an
idle owned-media verifier, a terminal RQ job state, and no RQ worker reporting
that job as current. A process restart may leave terminal RQ metadata without
an end timestamp, so that timestamp is never used as a substitute for the
terminal-state and worker-ownership fence. A blocked operation has finalized
scan work and released its lease and dispatch claim, so its visible source
cause remains available without preventing an independent new scan. An
interrupted operation retains the slot until the worker-exit fence completes.
For a ROM-targeted operation, the requested ROM IDs bound both the visible
total and the normal filesystem loop before quick inventory inspection,
present-state writes, provider publication, or checkpoints. Unselected ROMs
are not recorded as skipped merely because they share the selected platform.
The targeted flow also leaves platform-wide missing-ROM and firmware
reconciliation untouched.
Browser restoration first asks for the active slot, which prevents a completed
operation saved in local storage from obscuring an interrupted operation and
its supported resume action.

### Metadata, Localization and Media

- Parent metadata is provider JSON plus roms_metadata and filter-oriented roms_facets in `backend/models/rom/_metadata.py`.
- Components have RomComponentMetadata, preserving DLC/provider identity separately from the parent.
- Manual descriptions remain in `manual_metadata.descriptions`. Steam PC/Windows and ScreenScraper console descriptions retain validated language/source variants. English may be collected alongside the requested language, but stays in its English slot. A ROM with an IGDB identity may expose its persisted IGDB English summary as an explicit IGDB fallback; unrelated scalar legacy summaries remain historical data and are not an active v2 description fallback.
- `backend/config/scan_language.py` updates the existing shared language priority using administrative permission and compare-and-set checks. `backend/handler/metadata/metadata_locale.py` captures the effective locale into accepted scan commands; queued, scheduled and recovered work retains that snapshot.
- `backend/handler/scan_description_retry.py` shares the existing retry coordinator across unidentified and missing-description work. It selects at most five distinct games per operation and eight existing targets per game. Complete warm targets need no provider request; description-only repair avoids inventory and media work.
- `backend/handler/database/description_state.py` applies narrow provider-text patches with current identity, version/digest and execution-authority checks. Partial provider replies preserve valid variants and all stored manual text. Existing interactive matching and refresh paths use `backend/handler/metadata/manual_description_refresh.py` and the same provider/merge owners.
- PS3 provider lookups in IGDB, MobyGames and ScreenScraper remove only documented Sony disc and PSN serials: `BCAS`, `BCES`, `BCJS`, `BCKS`, `BCUS`, `BLAS`, `BLES`, `BLJM`, `BLJS`, `BLKS`, `BLUS`, `NPEA`, `NPEB`, `NPHA`, `NPHB`, `NPJA`, `NPJB`, `NPJG`, `NPJJ`, `NPJU`, `NPUB`, `NPUA`, and `NPUH`, each with a compact or hyphenated five-digit suffix. This provider-only preparation never changes source names, preserves unknown title tokens, and retains the original term if removal would leave an empty query. For a PS3 folder, the scanner reads only the bounded `PS3_GAME/PARAM.SFO` through its mapping-scoped read capability and prefers a valid `TITLE_ID`. A differing directory or filename ID records a visible scan conflict and does not issue an exact lookup. ScreenScraper first uses the accepted serial through its existing `serialnum` request; only no exact result continues to the established fuzzy title path. Its local fallback title index is the attributed GameDB-PS3 release fixture, with verbatim GPL-3.0 text and source record next to the data. It is never a provider, media source, regional inference, or catalog merge key. A serial identifies a provider release, never a catalog record to merge.
- Library images are RomComponentLocalMedia; uploaded/provider media is copied to owned resources as RomOwnedMedia or RomComponentOwnedMedia, with roles and placements. Manual IGDB matching retains the selected cover, screenshot and artwork inventory in IGDB metadata before legacy paths are generated. `handler/metadata/rom_media.py` then uses the same suppression-aware owned-media publisher to populate and later refresh the managed catalog.
- backend/endpoints/roms/media.py and backend/endpoints/roms/pc_component_resources.py expose owned media. `endpoints.responses.rom` remains the compatibility import facade, while `rom_requests`, `rom_types`, `rom_media`, `rom_schema`, and `rom_detail` own respectively request payloads, shared metadata types, file/media types, common ROM projection, and detailed/simple projections. This keeps Pydantic class identities and existing public imports intact. The v2 detail view selects overview, background and audio placements. A normal parent `pc-metadata-selection` downloads one selected provider or scraper Cover through the bounded HTTPS owned-image store, preserving its verified GIF, WebP, JPEG, or PNG bytes and MIME as a parent-owned `cover` candidate. It then selects that exact row with the existing version-checked parent Cover mutation. The active hero reads `/api/roms/{rom_id}/media/{media_id}/content`, not a generated `path_cover_*` derivative. Parent owned media verifies images with Pillow and accepts a libmagic-confirmed, bounded `video/webm` container only for the `hero` role, so WebM cannot relax image admission for covers, artwork, screenshots, or logos. The lightweight `SimpleRomSchema` factory uses that same endpoint for an eligible selected parent Cover, including scan socket payloads, without exposing the owned path. Component selection retains the corresponding component-owned candidate, and its detail hero reads `/api/roms/{rom_id}/pc-components/{component_id}/media/{media_id}/content`; neither flow can substitute a sibling or parent row. The separate legacy provider/scraper cover downloader preserves an `image/gif` or `image/webp` large cover as validated raw bytes at a matching `.gif` or `.webp` resource path, so its assets-backed hero receives the real MIME and can animate. Its small preview and other static cover inputs retain the existing generated derivatives. Header and decoded-image formats must agree before publication. Generated static thumbnails remain valid for legacy/list use, but do not replace an active owned hero source. Migration 0146 records an existing current cover only for rows whose original-source fields were all absent, preserving recoverable legacy media without creating assets or changing selected candidates. A legacy static derivative without a retained original URL or path is irrecoverable and must not be advertised as an original.

On a ROM's first confirmed identity transition, `handler/metadata/owned_media_initialization.py` deterministically chooses from the already published owned-media catalog only. It can activate one Hero and Logo, up to five screenshot-only Overview placements, and up to five duplicate-free Background placements interleaved from artwork and screenshots. Candidate rows must belong to the ROM, remain active, have an owned path, and not be operator-suppressed. For an automatic-pending Hero only, a bounded local read gives a decoded multi-frame image or the validated Hero-only WebM MIME preference over static candidates, then falls back to the stable row order. It never uses a provider URL, filename, label, or new provider request as animation evidence. The locked media setter persists one independent initialization state for Hero, Logo, Screenshots and Backgrounds. A role without an initial candidate is explicitly automatic-pending, rather than a deliberate clear. The normal locked provider, upload and Steam publication boundaries fill only pending Hero or Logo roles and append automatic galleries up to five without rotating prior choices. Steam marks only its own empty-gallery initializer as automatic. A manual select or explicit clear changes only its own role to manual intent, including an intentionally empty role, so later scans, metadata refreshes and provider changes cannot restore it. QUICK scan does not refresh provider media. Legacy rows are never backfilled or inferred from null pointers: a historical populated selection becomes conservative manual authority only when an explicit future first-identity transition reaches the policy. The policy neither fetches nor downloads media; provider admission, inventory bounds, suppression and deletion remain the existing authorities. Provider-media origin shown in the detail view remains provenance for that asset, not universal game or platform identity. Genuine animated-asset behavior requires later UAT with an already published real asset; this static implementation does not claim that proof.

A ROM-targeted media-only operation resolves each selected ROM through the existing
longest-path storage mapping before the worker starts. It therefore never runs a
NAS ROM through a same-platform local-root command, while the immutable
checkpoint remains responsible for detecting a genuinely changed or external
source. When a legacy media URL has no retained inventory yet, an explicit
ScreenScraper, SteamGridDB, or LaunchBox identity permits the normal selected
provider lookup to establish its actual-origin inventory; no URL is guessed as a
provider association.

### Provider image deletion and placement

Deleting parent provider media keeps its catalog identity as a tombstone with
`operator_suppressed=True`, removes its placements and clears its owned path.
Normal, media-only, COMPLETE and explicit provider refresh preserve this intent.
During media-only scans, provider transport or decode failures while hydrating
one ROM are advisory per-ROM warnings: the worker records the warning on the
durable operation, keeps every other configured provider origin eligible for
reconciliation, and preserves the normal scan-done signal for sibling work.
Normal scans and explicit refreshes keep their existing
failure semantics.
Automatic inventory disappearance instead uses a tombstone with
`operator_suppressed=False`; that candidate may return with a later inventory.
Uploads retain their separate deletion and placement behavior.

`backend/handler/database/provider_media_suppression.py` shares the persisted
suppression policy between optimistic download filtering and locked reconciliation.
Exact native IDs remain provider-qualified. Identical `url-sha256:` identities
also match across existing provider namespaces, only within the same ROM and role.
The digest comes from the existing normalized HTTPS URL. Native records without
a comparable persisted URL identity cannot be reconstructed or aliased by guessing.

Generic and Steam refresh batch suppression checks before downloading or storing
images, including Steam COMPLETE force updates. Repository reconciliation checks
again under the existing ROM version/parent lock and scan write fence. Legacy
cover/screenshot publication filters attempted downloads without changing stored
metadata URL lists. Filtered screenshots are regenerated together so their returned
paths retain their download order, without reusing paths indexed by the original
unfiltered list. Suppression is rechecked under the publication transaction's parent
lock and fence before staged output publication and again before association.
A deletion during download rejects that attempt; the existing batch abort removes
its private outputs. Publication failures retain the existing recovery protocol.
The bounded receipt walker preserves its advisory directory cursor, but a resumed
cursor that reaches its end makes one fresh pass within the same fixed step budget.
This promptly discovers a newly terminal crash receipt without weakening manifest,
content-proof, ownership, or scan-write-fence validation.
If a receipt directory disappears after its entry was read, the walker restarts
that bounded directory pass instead of trusting the invalidated directory cookie,
so later sibling receipts remain reachable.
Recent terminal scan attempts are also reconciled directly before the generic
walk. That priority path is limited to the normal receipt budget and performs
the same manifest and ownership checks, so an older cursor cannot defer a
current crash receipt behind live batches.

Removing a placement leaves an active candidate in the catalog. Steam inventory
reconciliation can seed empty overview/background surfaces again, so placement
removal is not a durable hide flag. There is no independent per-media hidden state
or restore endpoint. Explicit refresh does not restore operator-deleted images.
An ID-only metadata edit does not re-fetch its unchanged legacy cover, so a retained
cover-deletion decision cannot block provider identity updates or recreate media.

### Scan, catalog, and match ownership

`handler/metadata/sony_serials.py` prepares a transient provider query term
only for PS3. IGDB, MobyGames, and ScreenScraper call the shared helper after
the normal tag stripping and before their existing platform-bound search and
fallback sequence. It removes one recognized compact or hyphenated Sony serial
from that query term without changing the stored source name or path, and leaves
PS1, PS2, PSP, Switch, and unrelated title text unchanged.

The catalog-removal request owns exact exclusion intent in the same lifecycle
transaction as the active catalog removal. With exclusion enabled, the durable
identity prevents only that exact logical candidate from returning in later
scans. With exclusion disabled, `CatalogLifecycleHandler` removes active
metadata, provider associations, and ZA-owned media references while retaining
save, state, and play-session identity. It records generation-safe cleanup
intents: their unique key includes the locked retained identity and its current
removal generation. A later reconnect and removal therefore creates distinct
work without rewriting an earlier intent. Claim leases and intent versions
still fence stale workers, so physical owned-resource cleanup remains
asynchronous and is never reported as complete by the request. `FSRomsHandler` applies the persisted
catalog exclusion after configured filters in both `get_roms` and `count_roms`,
including nested candidates.

The scan lifecycle never treats a display title, normalized title, or provider
serial as catalog identity. Before identification it snapshots the complete
filesystem inventory and marks absent catalog identities missing. It retains an
exact mapping-aware logical-path match, then permits only the proof-specific
recovery described above for mapped nested directories. Legacy hash reassociation
continues only where the nested mapping proof-state gate permits it. Ambiguous
paths, hashes, and source identities remain separate records for operator review
rather than being merged automatically. The public catalog projection uses
`missing_from_fs`: present rows are active physical variants and missing rows are
historical entries.

`RomVersionTransition` records an append-only scan-originated ROM transition in
the same persistence boundary as a scan replacement. The ROM endpoint exposes
`scan_replaced_version` only when it can prove one exact prior version, current
incarnation, current canonical version, and a completed scan operation. The
frontend may use that typed result for one canonical refresh and retry; manual,
failed, duplicate, or otherwise competing updates remain ordinary optimistic
conflicts.

### Saves, States and Downloads

- Save and State are user-owned ROM assets with retained catalog identity, device linkage and visibility. Handlers are backend/handler/database/saves_handler.py and states_handler.py. SaveBackup is a separate owner-scoped ZIP aggregate; it validates archive topology without extraction and treats Windows restore paths as metadata only. Backup and note mutation lock resolution first checks the requesting user, and note deletion also checks the ROM; the owner chain is rechecked after locking. Backup deletion commits its ROM-fenced database transaction before deleting the owned ZIP under the same writer reservation, so a database rollback cannot remove a referenced archive. A subsequent filesystem failure can leave an orphaned ZIP; no persistent cleanup intent exists for this path.
- Device save synchronization uses backend/models/device_save_sync.py and backend/models/sync_session.py.
- Shared Game Download selection snapshots immutable evidence from persisted,
  scanner-created manifest members in backend/models/download_manifest.py. A
  visible and permitted ROM qualifies only with known source size at least
  4,000,000,000 bytes inclusive: a simple source uses its recorded file size,
  while a folder source requires exactly one complete neutral group and its
  persisted member aggregate. The scan lifecycle reconciles that inventory,
  classifies each member, and schedules
  `download_source_evidence_preparation.prepare_scanned_source_evidence` after
  the authorized write fence. Preparation claims only changed or missing source
  bindings, records content and block evidence, and reuses a ready version when
  size, timestamp, device, inode, and hash still prove the member unchanged.
  Thus a replacement, addition, or removal changes only the affected evidence;
  unchanged large files are not rehashed merely because another member changed.
  A ready detailed response projects the same persisted members, readiness, and
  category facts into the bounded selection contract. Detail reads and manifest
  creation never start a complete source pass. The manifest request accepts at
  most 4,096 unique positive opaque member IDs and locks them to that ROM's one
  FOLDER component before it snapshots exactly the selected ready members.
  Unknown, missing, stale, incomplete, or inferred zero-size facts expose no
  ready member. It returns a bounded 409 rejection when evidence is unavailable
  and never returns a partial folder. Below-threshold sources retain their
  ordinary direct-download path. Absent or non-visible ROMs still receive the
  generic manifest 404.
- Manifest IDs and member IDs are opaque and user-scoped. Manifest capture,
  revalidation, and member streaming resolve the ROM's current mapping revision
  for every source read, then recheck visibility, source identity, snapshot
  evidence, and safe relative-path resolution. The browser cannot supply a
  source-library path or enumerate persisted member rows.
- `GET /api/download-manifests/{manifest_id}/files/{member_id}` is the native
  standard-download representation for exactly one persisted original file.
  The path is stable while its manifest remains valid, but every request still
  passes the ordinary session, scope, ownership and ROM-visibility checks. It
  contains no bearer credential or source path. The member's captured snapshot
  is its quoted strong ETag, so a matching `If-Range` can receive one bounded
  `206` response and a nonmatching or weak validator receives the current full
  `200` representation. `If-Match` is evaluated before a source descriptor is
  opened, while malformed or unsatisfiable single ranges return `416` with a
  `Content-Range` size. The endpoint emits `Accept-Ranges: bytes`, exact
  `Content-Length`, original attachment filename and `Content-Range` using
  Python integers, including values larger than 4 GiB. Source identity changes
  fail closed as a path-free precondition failure; no old and new source bytes
  are combined. Each emitted interval remains bounded by the persisted block
  verifier and is not rehashed in full before a retry or resume.
- `GET /api/download-manifests/{manifest_id}/attachment` retains the same
  authorization, visibility, mapping-bound source preflight and safe persisted
  member destinations for the separate ZIP64 attachment compatibility path. It
  is not the native standard-original download route. Manifest creation uses
  the already prepared selected source versions and rejects pending or stale
  evidence rather than beginning a synchronous capture. Preparation remains
  scan-owned background work, not a queued transfer, polling workflow, second
  downloader, or ZIP cache. Read, mapping, identity, or evidence failures reject
  the manifest rather than exposing a partial ready archive.

  Source-version claim, publication and failure transactions lock their ROM
  before component/member/version rows. Publication and failure recheck the
  version's current owner chain after acquiring that lock and abort if it
  changed. The filesystem capture occurs between these short transactions; it
  is not an atomic database/filesystem snapshot.

  The persisted layout and block index define a verified logical download
  version, not an atomic mutable-storage snapshot. Capture-time SHA-256, CRC32,
  size, timestamp, device and inode are evidence, not proof that a later mutable
  read is unchanged. A versioned layout exposes its known length, quoted strong
  ETag and exactly one `bytes=start-end` or `bytes=start-` range. A current range
  receives `206`; a mismatched or weak `If-Range` receives a new full `200`;
  stale `If-Match`, lifecycle, mapping or source evidence receives a path-free
  `412`; malformed, suffix, multi or unsatisfiable ranges receive `416`. The
  interval composer reads only intersecting source bytes through bounded
  mapping-bound leases, does not materialize a ZIP or replay a prefix, and
  invalidates the representation before terminating a changed in-flight lease.
  A missing, changed or vanished old block cannot be recovered without a copy and
  fails closed. This standard attachment remains separate from the
  capability-detected enhanced direct-folder downloader.
  The response is `Cache-Control: no-store` and `X-Accel-Buffering: no`; no
  application-side archive path or durable full-archive cache is part of this
  contract. The proxy template must retain disabled response buffering and
  bounded continuous-transfer timeouts. Direct API evidence does not measure a
  proxy; a proxy buffering/cache claim requires a separately started and
  inspected proxy.

- Resumable transfer attempts, item states and event lineage live in backend/models/download_transfer.py; endpoints are backend/endpoints/download_manifests.py and backend/endpoints/download_transfers.py.
- Source changes invalidate manifests/transfers. The frontend consumes them via frontend/src/v2/data/adapters/legacy/services/api/downloadTransfers.ts.

**State Management:** SQLAlchemy and Redis hold backend state. Pinia holds frontend server state, route query parameters hold bookmarkable filters/tabs, and component/store state holds ephemeral UI. Language and UI preferences use frontend stores and useUISettings.

## Key Abstractions

**ROM aggregate with folder-download groups:** A parent Rom owns cascading
components and manifest members. PC-specific component metadata, media, and
notes remain attached only to their appropriate install groups; a neutral folder
group carries no PC classification and provides the shared folder-download
capability. See `backend/models/rom/_component.py`, backend/handler/scan_handler.py and
frontend/src/v2/components/GameDetails/PcComponents.vue.

**Storage descriptors and grants:** Composition-owned immutable descriptors authorize operations before path opening. See backend/handler/filesystem/storage_composition.py, storage_access.py and storage_policy.py. Descriptor-relative open and lifecycle primitives live in `storage_access_core.py`, with the established descriptor helpers retained at the `storage_access.py` facade; owned mutations are in `storage_owned_access.py`. Mapping lifecycle changes and removal safeguards live in `storage_mapping_lifecycle.py`, while the storage handler retains its public interface.

**Mapped PC downloads:** `endpoints/roms/files.py` resolves a catalog file against the platform-owned storage mapping before opening it. PC file rows are game-relative, so the resolver prefixes the ROM filesystem path for both ordinary game members and local `OST`/Soundtrack media; it then opens only the mapping-relative suffix through the existing descriptor and permission boundary. The category-mutation route derives a manifest-member path from either the full mapped ROM path or the catalog's game-directory path, so legacy catalog rows and current scans share one manual-classification contract without reading or changing source bytes.

**Provider normalization:** Typed adapter, provider handler, merge/priority policy and response schema preserve raw evidence while exposing common/localized fields. TheGamesDB and Hasheous platform maps use typed loaders in `za_tgdb_platforms.py` and `za_hasheous_platforms.py` over adjacent JSON data resources; their handlers retain the public typed API. See backend/handler/metadata/steam_merge.py, rom_media.py and backend/models/rom/.

**Frontend v2 tiers:** Domain-free primitives live in frontend/src/v2/lib/, shared composites in frontend/src/v2/components/shared/, and feature composites in frontend/src/v2/components/GameDetails/ or another feature folder.

## Entry Points

- FastAPI: backend/main.py, invoked by Uvicorn/Gunicorn or direct Python.
- Background work: backend/startup.py, backend/tasks/, backend/handler/redis_handler.py.
- Frontend: frontend/src/main.ts and frontend/src/PGDP.vue.

## Architectural Constraints

- **Threading:** Async FastAPI/Socket.IO coexist with RQ workers; blocking I/O stays in handlers/tasks.
- **Global state:** Provider handlers, config manager, Redis clients, Socket.IO handlers and storage composition are module-level infrastructure.
- **Circular imports:** The Axios client imports the router for 401 redirects. PGDP.vue lazy-loads app-shell pieces to avoid bootstrap cycles. V2 primitives must not import stores, services, router or i18n.
- **Storage safety:** The library root is external/read-only. Never write sidecars, exports or generated media there.
- **API contract:** Backend response schemas are authoritative; changes require OpenAPI regeneration into frontend/src/**generated**/.
- **Compatibility:** Do not refactor frozen v1 paths.

## Anti-Patterns

### Business logic in endpoints

**Metadata-learning review:** The transactional repository owns learning
evidence and rebuilds; its focused link-query projection owns the paginated,
visibility-filtered review read model. Active learned links are filtered by the
caller's visible platforms for both listing and revocation. An explicit metadata
unmatch retracts evidence by platform, source context and originating ROM, so
two ROMs with an identical source context cannot revoke each other's learning.

**What happens:** Routes query/mutate catalog state or implement provider/filesystem decisions inline.
**Why it's wrong:** Shared transaction, storage-policy, concurrency and response rules are bypassed.
**Do this instead:** Add a focused handler under backend/handler/database/, metadata/ or filesystem/.

### Treating PC components as independent ROMs

**What happens:** DLC/update paths become unrelated catalog records or files are flattened into the parent.
**Why it's wrong:** Install topology, manifest identity, component media and parent-qualified matching are lost.
**Do this instead:** Use RomComponent and RomComponentManifestMember under the parent Rom.

### Writing to the external library

**What happens:** Covers, uploads, exports or transformations write beside library files.
**Why it's wrong:** The archive must remain unchanged and storage policy rejects external mutations.
**Do this instead:** Use fs_resource_handler and owned storage descriptors.

## Error Handling

**Strategy:** Validate and authorize at the boundary, raise typed domain/storage exceptions, translate at endpoint/middleware boundaries, and preserve optimistic concurrency conflicts.

**Patterns:** protected_route and assert_rom_visible enforce access; guarded mutations return None and endpoints map that to 404 or 409; StoragePolicyDenied remains terminal; failed media mutations clean up owned files and scheduled cleanup retains deletion intents.

## Cross-Cutting Concerns

**Logging:** Structured logging in backend/logger/; admin log lines can be forwarded over Socket.IO.

**Validation:** Pydantic schemas, auth scopes, bounded paths, typed provider data and database constraints.

**Authentication:** backend/handler/auth/hybrid_auth.py supports session, basic, bearer/client-token and OIDC, composed with CSRF/session middleware in backend/main.py. Local password checks use independent Redis-backed, hashed account and source counters: eight failures per account and forty per source in five minutes. This accommodates shared NATs while limiting both credential stuffing and distributed account guessing. It applies to browser login, OAuth password grant and HTTP Basic, returns HTTP 429 with `Retry-After` while bounded, and does not inspect client-provided forwarding headers. Redis browser sessions are indexed by user, so a persisted local password change revokes every target-user browser session. Bearer/client tokens and OIDC flows are unaffected. `ROMM_SESSION_COOKIE_NAME` and `ROMM_CSRF_COOKIE_NAME` retain their standard names by default and can be set together for an isolated local stack sharing a browser host with another ZockArchive instance.

**Localization:** frontend/src/locales/ loads locale/namespace JSON via frontend/src/locales/index.ts; en_US is source, while provider/manual metadata localization is resolved in v2 composables.

---

Architecture analysis: 2026-10-15.

## Backend-specific current contracts

### API and download surfaces

Collection visibility projection lives in `endpoints/collection_visibility.py` and filters catalog and user-hidden ROMs before returning collections. Streaming routes remain in `endpoints/streaming.py`; `streaming_broker.py` owns broker addressing and requests, `streaming_sessions.py` owns Redis session expiry and ownership, `streaming_visibility.py` filters cached names, and `streaming_capabilities.py` and `streaming_requests.py` define save-state capabilities and request payloads.

The REST routers are included under /api in backend/main.py. Current central areas are /auth and /users, /platforms, /roms, /collections, /search, /music, /saves, /states, /screenshots, /firmware, /devices, /sync, /storage, /tasks, /config, /metadata-learning, /heartbeat, /stats, /logs, /streaming, /export and /feeds. The `endpoints/roms` package keeps its compatibility router in `__init__.py`; focused listing, lookup, content, mutation and provider-metadata modules own those route responsibilities while sharing the router base. `GET /platforms` remains the historical visible catalog, while `GET /platforms/scannable` projects only visible database rows with an active PlatformStorageMapping or a canonical fs_slug in the current filesystem inventory. The scanner projection never uses ROM count or a platform name as authority, so valid empty mapped or physical platforms remain eligible and stale missing/unmapped catalog rows do not. PC-specific routes are implemented in backend/endpoints/roms/pc_metadata.py, pc_component_resources.py and pc_automation.py. Download manifests are created by POST /api/roms/{rom_id}/download-manifests; member reads are under /api/download-manifests/{manifest_id}/files/{public_id}; selected folder attachments are under /api/download-manifests/{manifest_id}/attachment; transfer sessions are under /api/download-transfer-sessions. Chunked ROM upload is in backend/endpoints/roms/upload.py. Metadata-learning links are derived only from successful manual choices. An A-to-B correction stores the replaced target as an explicit negative feature example, while a full metadata unmatch retracts the matching source-context event in the same database mutation. `GET /api/metadata-learning/links` returns a bounded, offset-paginated active-link page for ROM readers and filters each source context through the same ROM-level visibility rule as ROM mutations. `DELETE /api/metadata-learning/links/{id}` applies that same source-ROM authorization before retracting one link and rebuilding derived links and local ranker state transactionally. Learning persistence follows a completed manual metadata update as a logged best-effort side effect, so an unavailable learning table cannot report an already persisted manual choice as failed.

### Owned-media delivery measurement boundary

The approved loopback Dev matrix found that three concurrent 4.3 MB parent-owned-media reads delayed small heartbeat, setup, and current-user controls, without reproducing the multi-second production observation. `backend/endpoints/roms/media.py` therefore streams authorized parent owned media in 256 KiB synchronous-iterator chunks instead of reading the whole file in the async endpoint. The route retains visibility resolution, owned-path access, MIME type, exact `Content-Length`, inline disposition, and `nosniff`. Starlette runs that iterator outside the request event loop, so a complete local media read does not block the control request before response transfer begins.

The bounded after run showed only a small local improvement, so it does not justify worker, timeout, proxy, Docker, Portainer, NAS, or storage tuning. If a real library still shows multi-second delay, measure the same control-only, media-only, and mixed matrix at the approved edge and correlate proxy queue timing, app-process CPU, and owned-storage latency before changing infrastructure. See `docs/analysis/phase80-connection-latency-measurement.md` for limits and the sanitized result.

### Resumable manifest ZIP integrity

Range-capable manifest ZIPs use a manifest-owned logical version, not a local or NAS snapshot. During the existing authorized capture scan, each member records CRC32, whole-member SHA-256 and contiguous 4 MiB SHA-256 block digests from the same bytes. The versioned algorithm, index revision, block size, ordered block lengths and digests contribute to the archive ETag with the persisted ZIP64 layout. A missing, malformed, reordered or incomplete index keeps an attachment on the forward-only ZIP path.

The block table belongs to the manifest and cascades on manifest expiry, revocation or deletion. It is not a game cache or a ZIP copy. Its storage cost is `ceil(member_size / block_size)` digest rows plus database row and index overhead. Creating a previously uncaptured manifest performs one complete authorized source read before the first attachment byte. That synchronous preparation is part of click-to-first-byte, separate from attachment-only latency. It is not durable background work and a client disconnect or task cancellation cannot promise to interrupt a kernel or NAS read already in progress. A read, mapping, identity or hash failure follows the controlled manifest-create rejection and never exposes a partial ready archive. A later delivery reads each requested source block into a bounded buffer, verifies the persisted digest and emits only that verified buffer slice. A changed or removed old block cannot be recovered without a copy and fails safely.

Before a range-capable response publishes headers, archive admission validates the stored representation and mapping revision sequentially for each selected member. Each mapping open, `fstat` and close executes in a blocking worker and closes before the next member, so admission retains scalar validation facts rather than one descriptor per member. Cancellation waits for a started admission worker to finish descriptor cleanup before the request releases. This avoids blocking the request event loop and leaves no attachment body or range headers when admission fails or is cancelled.

Metadata such as size, inode and mtime can reject obvious changes, but cannot prove source immutability, including when timestamps or size are reset. The index proves only the bytes subsequently requested and verified. It does not make capture atomic across files, detect an arbitrary unrequested later mutation, or establish an immutable storage generation. Archive admission authorizes and structurally checks members sequentially, closing each descriptor before the next; it is not a substitute for block verification during delivery. Delivery uses a one-slot async bridge. Its worker opens one mapping-authorized descriptor for one requested block, seeks and reads the complete persisted block, compares SHA-256, closes the descriptor and only then makes the requested slice available to the response iterator. Blocking source I/O and hashing therefore stay off the event loop, queue backpressure prevents read-ahead, and cancellation waits for the worker cleanup before releasing its limiter slot. A failure after headers invalidates the representation and terminates the partial body because HTTP cannot safely replace an already published status.

### Auth and permissions

Role is user or admin in backend/models/user.py. Admin bypasses the granular matrix. Users receive PermissionGroup grants and UserPermissionOverride changes for read, write and delete over catalog, assets, devices, playlists, firmware, users, tasks and logs. backend/handler/auth/hybrid_auth.py accepts Redis sessions, Basic, HS256 OAuth bearer tokens, hashed rmm_ client tokens, optional OIDC and optional kiosk read access.

### Database, Redis and storage

MariaDB is the default driver. MySQL and PostgreSQL are supported by backend/config/config_manager.py and Alembic. docker-compose.yml includes MariaDB for ZockArchive and a separate PostgreSQL service for Authentik. The production Portainer stack uses MariaDB 11.3 and Valkey-compatible Redis runtime state.

The image-only Portainer release stack exposes provider inputs using the runtime
names consumed by backend/config/**init**.py: `IGDB_CLIENT_ID`,
`IGDB_CLIENT_SECRET`, `MOBYGAMES_API_KEY`, and the `STEAM_API_*` family. Its
Compose mapping accepts matching legacy `ZA_`-prefixed inputs only as fallbacks, so
an explicitly configured runtime name wins. This compatibility boundary is limited
to the release stack and does not change the retained Git-source stack contract.

StorageRoot and PlatformStorageMapping in backend/models/storage.py model external_read_only roots and versioned platform mappings. A platform owns a deterministic, id-ordered collection of active mappings, so several non-overlapping direct Games children can share one platform without replacing one another. PlatformStorageMapping remains the durable owner of each normalized `(platform_id, storage_root_id, relative_path)` disposition, while SetupFolderExclusion in backend/models/setup_folder_exclusion.py owns the mutually exclusive explicit "do not scan" disposition for that direct root-relative path. Setup assignment locks and validates the root, rejects duplicate or overlapping resolved paths, preserves audit snapshots and optimistic mapping revisions, then reconciles every folder independently in one transaction. It never moves an existing mapping merely because a later folder selects the same platform.

The mapping scan coordinator emits one immutable MappedScanCommand per active mapping, in mapping-id order. A catalog path resolves to exactly one owner, and the mixed scan excludes every mapped platform route plus persisted setup exclusions from legacy fallback. Consequently a physical direct Games folder is scanned at most once. The 0148 migration only removes a surviving historical platform-wide unique constraint after dialect inspection. It preserves rows and audit history on MariaDB, MySQL, and PostgreSQL, and its downgrade refuses to restore singular uniqueness while plural platform data exists. After completed setup, `GET /setup/folders/assignments` gives an authenticated administrator a bounded current-discovery projection of every direct-folder disposition, including a pending suggested or excluded state for a newly discovered child. A changed direct-child inventory never reopens setup for an enrolled administrator. `POST /setup/folders/assign` atomically writes the current complete set and deactivates only vanished direct mappings during that explicit save, preserving an audit trail and avoiding stale scan paths. An administrator may explicitly replace an active direct mapping with `excluded`; the transaction deactivates that mapping before creating the mutually exclusive exclusion, and a later explicit platform selection creates a new mapping. Changing one active platform directly to a different platform remains a conflict. It is not the unrelated config-file exclusion list. backend/handler/storage/read_context.py validates mapping revision and root health. backend/handler/filesystem/storage_policy.py permits only resolve/list/stat/read/scan/hash/stream/download on external roots; writes go to classified ZockArchive-owned roots.

### Archive and filesystem implementation boundaries

`utils.archives` is the compatibility facade for archive callers and legacy
patch points. It re-exports the established archive exception, readers, member
helpers and command bindings, then supplies its current subprocess, timeout,
logger and streaming bindings to the command-backed leaf functions. The private
leaves have one responsibility each: `archive_classification` detects archive
formats, `archive_readers` reads native formats, `archive_members` enumerates
and streams command-backed members, and `chd` parses CHD headers. Production
callers therefore keep importing `utils.archives`; leaf modules do not become a
second public archive API or capture independent command dependencies.

The storage mutation inventory records archive extraction against
`utils.archive_members`, the implementation boundary that creates and removes
owned temporary members. The `utils.archives` facade remains an import and
patch boundary only, so policy discovery continues to inspect the code that
performs the filesystem mutation.

`FSRomsHandler` in `handler/filesystem/roms_handler.py` remains the filesystem
facade and singleton boundary. It owns the existing public methods, typed
exports, archive-reader injection, storage-policy callbacks and transfer-limiter
seams. `rom_category` contains pure category matching, while `rom_scan` and
`rom_scan_hashing` perform scan discovery and archive-member hashing through
facade-supplied dependencies. `download_manifest_transfer` owns immutable
manifest evidence, verified source leases, revalidation and streaming cleanup.
`pc_rom_operations` owns PC source validation, inventory and component work
through authorized callbacks. These leaves import sibling modules directly and
must not import the filesystem package initializer or bypass mapping revision,
read-only storage policy, safe relative paths, or catalog authorization.

Archive member enumeration uses a no-output interval per extractor, not a total
byte-processing budget. A continuously streaming large 7z or RAR may therefore
finish, while a stalled extractor fails closed. The affected ROM retains a raw
container hash and no `archive_members`, and the existing scan-operation warning
records its game name without exposing a storage path. Other ROMs, mappings and
platforms continue, so an archive-member timeout alone does not fail the scan.
RetroAchievements extraction treats the same incomplete inventory as an absent
optional RA hash for that ROM; it never converts the evidence failure into a
platform-level scan failure.
ISO files take the ordinary file path. Windows folders such as FitGirl repacks
remain one nested ROM and their files are not content-hashed during discovery.
The Windows quick inventory is metadata-only (names, stat fields and bounded
directory traversal), while owned-content proof protects only ZA-owned staged
media and generated outputs, never library game bytes. Its finite byte-aware
proof budget consequently cannot terminate a PC library scan. An explicit PC
subfolder choice reclaims a same-named missing catalog child from an older
mapping before inventory reuse. It rebuilds that child's files at the active
mapping path and reaches the normal completion fence, which retires the chosen
parent before a later quick scan can rediscover and metadata-match it as a
separate game. Local folder structure decisions are scoped to the storage
mapping and exact relative path. A complete structural fingerprint and classifier
version must still match before a decision is reused; changes require review.
Operator confirmations and revocations have local audit events and do not create
identity confirmations or community learning evidence. The caller enforces scan
permissions and supplies a fresh complete inventory. The same recovery also
applies to an ordinary missing Windows
game after an explicit direct-mapping rename, but only when an inactive mapping
on the same storage root yields the exact same mapping-relative game suffix.
It reuses the existing catalog row and rebuilds its PC files, including local
soundtrack rows, rather than creating a duplicate or guessing by display name.
A rejected
generated-media proof remains fail-closed: when the scan can associate it with
a ROM, it persists a failed result with the platform and game, increments the
owned-content timeout counter, keeps earlier results, and ends the durable
operation as failed after later work has completed. Recovery retains the
ambiguous owned-media receipt instead of publishing it.

Scan lifecycle recovery clears an active execution slot only after the durable
row is blocked and both its worker lease and dispatch claim are absent. A
blocked row finalizes its scan work, while an interrupted row remains fenced
until the owned-media verifier and live-worker ownership checks permit
recovery. This distinguishes an RQ status record retained after a worker
restart from a live writer, preserving the fencing boundary while safely
releasing stale blocked attempts for a new scan.

### PC models, metadata, DLC and descriptions

RomComponent and RomComponentManifestMember in `backend/models/rom/_component.py` represent
base, update, DLC, hotfix, language_pack, extra, unresolved, and neutral folder
groups with relative paths, size, SHA-256 and missing-file state. The neutral
`folder` group exists solely when a scan has a complete folder inventory and is
the shared whole-folder download source for PC and console games. It represents
either a verified directory tree or exactly one verified single-file member.
The complete inventory is published only by an authorized non-metadata scan
lifecycle through the neutral folder-download reconciler. The existing PC and
PS3 contracts remain authorized during `ScanType.QUICK`; other platforms enter
the new folder-inventory path only outside that scan type. PS3 can materialize
a missing neutral inventory only after visibility is checked for its authorized
manifest request, including a known small source: preparation asserts no member
count and the verified result must meet either 4,000,000,000 bytes inclusive
or more than 20 members. Existing PC component paths remain intact. Additional
platforms require an already recorded size of at least 4,000,000,000 bytes
inclusive before scans enumerate or hash source files. Unknown or smaller
additional sources are never estimated or hashed for this feature.
`current_windows_quick()` remains a Windows execution context, not a
replacement for the scan type gate. Detail responses and shared-manifest
requests consume complete evidence within the same authorized manifest chain;
they neither scan, hash, nor estimate for additional platforms. It is not
projected as a PC component or eligible for PC metadata/media workflows. A
ready whole-folder download projects only its neutral folder inventory to the
client. The parallel base, extra and other PC classification components remain
catalog metadata, but never duplicate an original member in native manifest
selection or transfer accounting. Windows catalog discovery retains `.nfo`
companions in the ordinary file projection as well, so the Files and Download
views describe the same scanned source set.
Each manifest member also stores its scanner-derived download category and
structural classification, while an operator category takes precedence and
survives later scans. The protected single-member category endpoint is the
only mutation boundary used by the Files-tab single and batch editor; it writes
the override without reading, copying, moving, hashing or otherwise modifying
the source. An explicit Unassigned selection, including the established
null-category manual-removal operation, is persisted as unassigned so an
automatic manual classification cannot silently restore a removed document.
Resetting the override sends the separate `reset_to_detected` signal, clears
the manual value and restores the scanner category. The Files tab refreshes this projection after a mutation, and
the Download dialog only links users back to that editor rather than introducing
a competing category authority. The category set is main game, updates and patches,
DLCs, expansions, soundtrack, manual, artbook and extras, and unassigned. The
classifier recognizes the known OST aliases alongside folders and uses wrapper
paths without collapsing a whole game into a generic folder. A manual category
can correct an ambiguous file, including a PDF as a manual, without copying the
source; the existing media/manual projection reads that same member through its
manifest-relative path and the content route serves an allowed manual document
inline. Components
store browser readiness from known manifest markers, not byte size or member
count. In particular, PS3 disc, PARAM.SFO, and EBOOT markers identify a
structure-bound main game, while standalone ISO, NSP, XCI, archives, and small
installer sets remain browser-ready. `DownloadSourceVersion` remains the
separate, immutable authority for per-version evidence readiness. A bounded
scanner/detail follow-up can reclaim an abandoned preparation lease, while a
download click only consumes its state. The pure
`handler/filesystem/download_classification.py` classifier uses these persisted
facts without opening sources, so download previews never trigger a full hash.
The Windows quick-inventory fingerprint includes the file-projection revision.
When companion-file projection changes, an otherwise unchanged mapped source is
reconciled once through the regular scan write fence instead of reusing a
baseline whose catalog rows predate that projection.
top-level `OST`/`Soundtrack` folder is intentionally projected both as local
soundtrack media and as an `extra` component: the former powers the Media player,
while the latter gives the ordinary, manifest-authorized download flow a
selectable folder and individual files. RomComponentMetadata, local media, owned
media, placements and notes preserve component-specific catalog data.
pc_match_handler.py collects review candidates from IGDB, Steam, MobyGames,
SteamGridDB and LaunchBox. pc_steam_enrichment.py applies guarded Steam data.
LaunchBox resolves confirmed local `DatabaseID` values from its read-only XML
catalog before attempting a remote cache lookup, so an explicit local match can
survive a later filename spelling variation without inventing a title match.
Metadata learning keeps explicit replacement evidence as logistic ranking data.
When only manual confirmations exist, it instead derives a local positive
feature profile from at least two distinct observations. The scan resolver
still requires two independent contexts for the proposed provider target, a
real ranked alternative, separation, and agreement on protected signals; it
does not turn repeated confirmation of one context into an automatic match.
Candidate lookup excludes archive syntax and standalone ordinals, and a
positive suggestion additionally needs multiple identity-bearing terms shared
with a retained original confirmation context plus at least one source anchor
matching that candidate's selected title. A strict near-spelling match keeps
ordinary internal one-edit corrections or adjacent transpositions reviewable;
it never treats a leading-character substitution as an identity anchor. A
shared local naming suffix cannot establish a game identity.
An explicit base-game marker in the original context cannot be learned as an
expansion target. These guards leave uncertain or out-of-context names open
instead of replacing their search term with a learned provider title.
On a learner-version change it rebuilds only the derived projection and model
state from retained active confirmations, never inventing or mutating labels.
DLC matching is limited to related IGDB expansions or validated Steam DLC.
manual_description.py stores locale-keyed descriptions and resolves exact locale,
English and provider fallbacks.

Manual metadata-learning evidence is deliberately separate from provider lookup:
only a completed, explicit provider-ID mutation records a platform-scoped source
filename and selected provider identity. Manual search may use an operator-edited
query to find candidates, but confirmation, quick scan, identification and
explicit unmatch use the same canonical original ROM filename. The edited query
is provider assistance only, never training input. A-to-B correction may retain
the consciously replaced target as explicit negative evidence, while automatic
matches and IDs of unknown origin never become labels.

The review queue exposes bounded `GET /api/intelligence/review/cases` pages
and separately paginated case history via `GET /api/intelligence/review/cases/{id}`.
Search, platform, status, date and model filters run in SQL with stable ordering.
A non-administrator sees a case only when its ROM, platform and every current
candidate-evidence source are visible and the reference set is complete. The
case detail resolves current evidence references in a single bounded query. The
history page returns compact metadata without candidate evidence. Rank values
are ordinal diagnostics, not
probabilities; a candidate-free case is distinct from unavailable diagnostics.
A synchronisation flag and administrator-only missing-diagnostic count expose
projection lag without interpreting it as model quality.

The review projection keeps scan diagnostics apart from authoritative manual
learning events. The canonical scan checkpoint carries bounded decision facts;
a savepoint appends an outbox entry without turning it into a training label.
A low-priority worker projects bounded batches into mapped-ROM cases and
scan observations. Candidate event references are private until a read path
checks the source ROM and platform permissions. A review generation and the
local learning-state revision support change detection; authority reconciliation
is incremental and may temporarily lag behind an explicit correction.

Unprocessed outbox records are retained for retry. Successfully processed
records are eligible for removal after 30 days, and failed records after 90;
aggregate failure counters remain. An enqueue failure is recorded on the scan
item and recovery reuses the checkpoint only if its digest and attempt still
match. When the original facts are no longer available, the loss is counted,
not reconstructed. Older observation payloads can be compacted after 90 days;
the latest observation per case and idempotency keys remain, while UTC daily
summaries retain counts and group facts. Detailed historical facts are then
unavailable. These diagnostics are not quality measurements or probabilities.

`MetadataLearningRepository` owns durable personal confirmation and retraction
events. It invokes `LearningEvidenceLifecycle.rebuild()` in the same transaction
to replace active exact-link and provider-qualified scan-candidate projections,
recompute ranker state, and only then advance `derived_state_version`. A manual
confirmation can retain compatible native provider links together for one ROM
context. A provider correction retracts only that ROM's old link for the
corrected provider, while an explicit whole-ROM unmatch is the only operation
that retracts every active relation in its ROM context. Repeated imports or
duplicate files with the same platform, context and provider target remain one
semantic observation, not independent training evidence. Retraction is
idempotent and derived rows are rebuilt only from surviving confirmations, so
withdrawn evidence cannot reappear. A context with several provider targets
retains one target per provider namespace when all evidence proves the same
catalog identity; differing targets inside one provider namespace fail open.

`backend/handler/scan_metadata_context.py` calls its process-local
`ScanDecisionResolver` once for each scanned ROM before the normal provider
pipeline. The resolver first obtains the local derived-state and model versions,
reads exact links and at most `MAX_CANDIDATES` token-indexed candidates, then
merges Community evidence and repeats the local and Community observations.
It can consume a learned result only when both reads describe one coherent
authority state. Local changes return `learning_state_changed`; Community token
changes return `community_snapshot_changed`; missing or failed state reads
return `missing_learning_state` or `learning_state_unavailable`. The scan
context preserves an attributable OPEN result for an unexpected resolver
failure. OPEN contains no learned target, so the existing conventional provider
detection stays available during learning, database/cache/service, training,
queue, or resource failure.

The resolver has separate process-local LRU caches for decisions and
provider-qualified query variants. Each is bounded to 100,000 entries and
128 MiB, with deterministic eviction and lifecycle counters. Its decision key
contains platform ID, normalized source context, local derived-state version,
local model version, and every active Community generation, projection, exact
reference, and validity token. Variant entries add provider and variant index.
The resolver reads all authority tokens before either cache can be used, so a
local correction or retraction, Community retraction, catalog activation or
rollback, contradiction, stale state, or validity transition makes prior
entries unreachable immediately. A restart begins with empty caches; TTL is
not an authority mechanism. Cache-accounting failure is a miss, never a reason
to trust cache state over the repository or Community projection.

The current lifecycle deliberately remains synchronous. No learning rebuild is
queued or dispatched because the required isolated MariaDB/cache evidence does
not yet demonstrate a revision-bound recovery path that preserves this
transactional authority invariant. Existing scan-operation dispatch may only
be reused after a later decision proves revision-bound claims, idempotency,
recovery, and stale-result rejection. Until then, a failed transaction commits
neither the authoritative event nor a partial projection, and scanning does not
depend on a worker, queue, or service becoming available.

An `exact` decision remains only a provider-qualified target that the existing
provider path must resolve and validate. A `suggestion` is a rank-ordered manual
review hint, not an assignment or a calibrated probability. It is displayed with
its localized evidence in manual matching and never replaces the scanner's
original provider-search text. `open` makes no learning claim. Sequel, edition,
serial/product code, region, language and contradictory provider identity remain
hard guards. Repeated confirmation of the same ROM, context and provider target
is not independent evidence. No scan result adds, replaces or retracts learning
evidence, and no existing library is bulk-reclassified.

For an `UNMATCHED` scan and a newly discovered, still-open `QUICK` scan only,
the resolver can expose a finite, provider-specific lookup grammar: the
original provider-safe name, its deterministic Unicode transliteration when
different, and at most one independently supported transformation. The
transformation is a repeated trailing local-label grammar from at least two
distinct confirmed source names and selected game identities, not a previously
selected title or provider identity. A terminal local marker may transfer across
an immediately preceding regional tag only when the marker itself has that same
independent support. The full folder or file source context, including its
region, stays stored for identity checks. The grammar rejects edition, language
and serial tokens. These are lookup inputs, not title equivalence or
assignments. Hash and exact provider-ID paths run first,
every provider retains its platform validation, and ambiguous, conflicting or
withdrawn evidence leaves the scan open. The resolver merges active personal
evidence ahead of read-only approved catalog evidence. Community observations
are independent by stable package evidence key, never by package row, ROM, or
import count. Cache entries contain the platform, source digest, provider and
variant index plus the personal derived-state version and active community
generation/projection tokens. Generation IDs and the nullable lifecycle marker
have a deterministic token order, so activation, rollback, retraction,
failed-generation transition, or concurrent token change fails open.
`ScanSourceEvidence` receives the scanner's `FSRom.fs_name`: a direct source
file name for flat entries and the game-directory name for nested entries. ROM
member hashes remain a separate provider path, so a learned folder-name grammar
never substitutes a main-file hash or changes catalog source identity.
`LocalLearningRanker` remains a deterministic ordering model. LogisticRegression
was considered but would add a dependency and still would not calibrate sparse,
revocable evidence, so ranks are never probabilities. Measuring unseen-name and
multi-platform transfer quality remains live UAT, not evidence claimed here.

#### Offline candidate evaluation and activation boundary

`MetadataLearningRepository` and `LearningEvidenceLifecycle` remain the
authority for active personal corrections and their explicit replacement
negatives. A proposed alternative, an unresolved candidate, or an unselected
search result is unknown evidence, not a negative label. The active Community
projection remains the separate read-only authority for approved, revocable
Community provenance. It can contribute only while its generation, provenance,
independence and protected context are eligible. Personal authority keeps
precedence over a conflicting Community observation.

The offline candidate experiment replays frozen `ScanDecisionResolver` inputs
against an immutable fixture. Its eligibility policy preserves provider,
platform, game identity, edition family, source, independence key, lifecycle
state and model/catalog versions. Platform, serial, sequel, region, language,
edition and contradictory-identity conflicts veto transfer before rank ordering.
Its fixture validation rejects each game identity, edition family,
provider-source identity or Community independence key reused across splits.
Retraction, withdrawal, conflict, rollback, or an incoherent version immediately
excludes derived personal and Community evidence. A later reversion never
revives evidence that is no longer valid.

The evaluator and its review-input projection are fixture-only, offline and
non-activating. They do not add a resolver, endpoint, queue, deployment, model
promotion, or user interface. They preserve only bounded reasons and priority
inputs for a later review workflow. The existing `ScanDecisionResolver` remains
the active fail-open reference: exact decisions still require provider
validation, suggestions remain review hints, and unsafe or unsupported cases
remain OPEN with normal provider detection available. A candidate model cannot
become active until quality, error-risk and calibration budgets are declared,
met on appropriate evidence, and later approved by a human.

A manual confirmation may include several explicitly selected provider IDs. The
endpoint records one provider-qualified learning relation for each non-null
selection after persistence, always from the original filename and platform.
Its stable idempotency key prevents a repeated save from adding duplicate
evidence. Unchecked search candidates leave existing provider links and learning
state untouched.

Manual console searches ask every enabled provider once with the operator's
title. Only a provider with no result receives a small sequential fallback set
from `manual_match_search_variants`: article ordering, Unicode punctuation and
one characteristic post-separator title, including a confirmed ROM's canonical
name and retained alternative names when available. The helper never drops numbers,
edition markers or platform terms, rejects fallback candidates whose title adds
a suffix such as DX, Redux or Remake, and deduplicates only within the same
provider-native ID. A provider exception is retained as a bounded response
warning rather than retried as a false no-result, so the dialog can keep other
provider candidates selectable. SteamGridDB remains a separate cover source and
is never used to merge or replace catalog metadata.

Manual match persistence accepts provider identities only from the IDs explicitly
submitted by the operator. IGDB external-game references may describe related
records, but they cannot overwrite a selected or unselected Steam identity when
an IGDB result is merged into a manual update. The scan path remains separate:
it applies Steam only from the configured Steam-source policy. Match-result
presentation may place compatible provider candidates together, but retains
each provider namespace, ID, platform ID, cover origin, and localized
description independently. This is a search aid, not an identity or media
merge. Provider descriptions remain source facts: a confirmed provider link
does not make its text universally correct. The Jurassic Park report is a
confirmed provider-text conflict; the reported Monopoly and Montezuma text
observations require origin tracing before being treated as faults.

The manual ScreenScraper setter re-fetches a selected native ID and requires its
title to match the confirmed identity after Unicode transliteration and separator
normalization. This keeps provider-specific display accents or punctuation from
discarding an otherwise valid platform-filtered selection, while still rejecting
different words such as sequels or editions before persistence.

Learning never owns media. Only the validated provider application path may
publish provider-qualified media, with its existing suppression, duplicate and
per-role ten-item capacity checks. A learning suggestion cannot fetch foreign
media, retry deleted or suppressed images, or start a completed game's media
sweep. `backend/tools/phase72_learning_measurement.py` supplies a disposable
100,000-record synthetic check of the bounded index and rank boundary. Its
observations are not a production quality or latency claim; browser UAT remains
the acceptance boundary for an isolated fixture scan.

`backend/tools/phase88_learning_evaluation.py` owns a versioned offline
evaluation fixture and baseline observation. It validates label provenance and
identity/family-safe splits before reporting frozen-candidate outcomes. Its
100,000/500,000 in-memory profiles record bounded local-process work only. The
tool writes solely below `TMPDIR`, loads no application configuration, and
cannot mutate scan, catalog or learning state. Its repeatable command, metrics
and limits are documented in `docs/analysis/learning-scan-evaluation-baseline.md`.

Manual IGDB matching retains its complete cover, screenshot and artwork source inventory in `igdb_metadata.provider_media`. The explicit parent-media refresh chooses that retained provider inventory before legacy URL fields. For older manual matches that retain only a known IGDB id, it restores this inventory from that same provider record before reconciling screenshots and artwork. Provider-media suppressions remain durable and are checked before every candidate is republished. Media publication and first-selection writes use a deliberately narrow locked aggregate; the manual-match PUT reloads the standard detailed aggregate before serialization, so response-only relations remain eager-loaded without weakening lazy-load guards.

Provider-owned media is serialized through `RomOwnedMediaSchema` with its concrete
`provider`, `provider_media_id`, and role. The persisted inventory is keyed by
actual origin, so IGDB and SteamGridDB candidates are reconciled independently,
without metadata-source ordering. A media-only operation obtains each selected
origin independently, even if that origin already has retained candidates. A
response must confirm the expected provider ID before it replaces that origin's
snapshot. An unavailable, disabled, denied, or unconfirmed response leaves its
last known snapshot intact, while a confirmed empty response retires only that
origin's inventory. LaunchBox `Banner` images from remote or locally mirrored
catalog media project only to optional Hero candidates, while its `Fanart -
Background` and `Clear Logo` types remain artwork and logo. SteamGridDB grids
remain covers and Heroes are a distinct owned-media role, never artwork. Hero
inventory explicitly requests and
paginates both the static and animated provider types, so an `image/webp`
animation follows the same validated owned-media path as a static image. The
shared publisher admits no more than ten
provider-owned rows for each cover, screenshot, artwork, logo, or Hero role;
uploads, selected rows, legacy excess, and foreign media remain intact. It checks
suppression and retained identities before I/O, rechecks capacity under the
publication lock, and reports URL-free added, present, suppressed, duplicate,
missing-association, or provider-failure outcomes. A bounded download failure
is per candidate, allowing later eligible candidates to fill remaining capacity
without replacing retained media. A seeded admission chooses candidates without
source-order bias, then interleaves providers for publication; only a real
publication failure admits one bounded successor, so animated candidates use
normal priority selection without a forced ratio. `added` is emitted only after
a new owned-media row is published; retained rows are `present` and unattempted
capacity candidates are not reported as additions. UploadSizeLimitMiddleware
rejects an oversized multipart request before the body is spooled with the same
`media_too_large` 413 detail contract as the endpoint's post-multipart 10 MiB
role check; neither boundary raises the configured upload limit. ScreenScraper
association is
title-safe and an unlink removes only that origin's retained inventory and manual
source eligibility. LaunchBox projects Box Front covers and Screenshot images as
well as Banner Hero, background artwork, and Clear Logo candidates.
ScreenScraper maps game `fanart` and `wheel`/`wheel-hd`
to artwork and logo candidates. LaunchBox maps `Banner` to Hero while its game
`Fanart - Background` and `Clear Logo` image types retain their artwork and logo
roles. `launchbox_handler.local_images` owns the shared remote and local image
candidate discovery, while `launchbox_handler.media` builds the provider record
and keeps the public metadata facade. Libretro keeps Named Snaps,
Named Titles, and Named Logos separate: Snaps become screenshots, Titles use the
existing durable title-screen URL/path lifecycle, and Logos become logo candidates.
Its bounded directory-listing adapter distinguishes a confirmed empty listing
from an unavailable listing source. A listing 404 records the existing per-ROM
provider warning and retains cached or persisted title-screen references rather
than treating it as a successful no-match.
The local ES-DE gamelist parser retains its own
fanart and marquee semantics and is not treated as a remote provider inventory.
Their native IDs, author, dimensions, MIME data, and lock state remain in the
persisted provider inventory; locked entries are excluded before owned-media
download. A provider refresh may add a non-suppressed candidate, but never
selects an active logo or changes a selected cover, placement, upload, or
optimistic expected-version choice. Legacy URL-only IGDB metadata remains
readable in detail and scan response projections until the next
provider-qualified refresh. Those URL values keep their URL-derived suppression
identity; a response never invents a native provider ID for historical rows.

`PUT /api/roms/{id}/media/logo` makes the optional active-logo choice under the
ROM version lock. It accepts only an active, same-ROM `logo` candidate and may
clear the pointer; deleting the selected candidate clears it in the same catalog
mutation. Detail serialization exposes the selected candidate only through its
authorized owned-media content route, not its owned storage path. Logo candidates
are therefore not gallery placements and cannot become artwork, screenshots, or
backgrounds.

#### Current provider-media refresh

An explicit same-ID choice in the metadata match dialog uses `POST /api/roms/{id}/media/refresh`;
ordinary ROM edits with an unchanged serialized IGDB ID do not contact the provider
or publish media. Both explicit paths retrieve the current provider catalog before
reconciling it. A confirmed catalog,
including an empty catalog, replaces the retained provider snapshot. An empty
snapshot never retires catalog rows, placements, selected covers, uploads, or
`provider_media_suppressions`; a lookup failure leaves the prior snapshot intact.
ScreenScraper's selector heartbeat checks the unauthenticated infrastructure
response (`infraInfos`); it is intentionally not evidence that the separate
authenticated account or game-media request will succeed.

#### Provider-media capability and evidence boundary

This table describes game-media roles, not a promise that every metadata
provider supplies every role. `response` means a confirmed provider response;
`retained cache` means the last confirmed per-origin inventory; `fixture` and
`code-only` are non-live evidence. The Phase 60 verification did not issue
live third-party requests.

| Provider          | Game-media role / actual source                                                      | Configuration and evidence                                                       | Explicit boundary                                                                                                                             |
| ----------------- | ------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| IGDB              | cover, screenshot, artwork from typed API response and retained inventory            | selected configured source; code and retained-cache contract                     | no game-logo producer                                                                                                                         |
| Steam             | cover, screenshot from typed API response and retained inventory                     | selected configured source; code-only                                            | no artwork or logo contract                                                                                                                   |
| SteamGridDB       | grid cover, hero artwork, logo from its game response                                | selected configured source; fixture/code and retained cache                      | response can be absent; no inferred roles                                                                                                     |
| ScreenScraper     | box cover, screenshot, fanart artwork, wheel/wheel-hd logo                           | selected configured source; code/fixture; authenticated account response blocked | green `infraInfos` health is not account/media authorization; 403 is reported, not retried or changed                                         |
| LaunchBox         | `Fanart - Background` artwork and `Clear Logo` logo from Metadata.xml/index/CDN path | configured local/read-only source; code/cache                                    | public LaunchBox HTML was not live-tested and is not an evidence source                                                                       |
| MobyGames         | cover and screenshots only                                                           | configured adapter; code-only                                                    | no retained refresh, artwork, or logo contract                                                                                                |
| RetroAchievements | cover, screenshots and achievement badges                                            | configured adapter; code-only                                                    | badges are not game logos and have their own resource path                                                                                    |
| Flashpoint        | existing cover URL only                                                              | disabled/code-only                                                               | a `Logos` URL segment is not role evidence                                                                                                    |
| HowLongToBeat     | cover plus completion metadata                                                       | disabled/code-only                                                               | no artwork or logo contract                                                                                                                   |
| Hasheous          | identity/proxy and existing image data                                               | disabled/code-only                                                               | not an independent game-logo producer; source identity is retained                                                                            |
| Playmatch         | match identity proxy                                                                 | disabled/code-only                                                               | no native game-media or logo producer                                                                                                         |
| ES-DE gamelist    | local cover, screenshot, fanart, marquee and title screen                            | local parser/fixture                                                             | local semantics, not a remote inventory or universal layout guarantee                                                                         |
| Libretro          | box cover, Named Snaps screenshot, Named Titles title screen, Named Logos logo       | public adapter fixture/code; `SCAN_MEDIA` gates each extra type                  | Named Titles use the existing durable title-screen path, never screenshot/background; unavailable listings warn per ROM and retain prior data |
| TGDB              | platform logo                                                                        | code-only                                                                        | a platform logo is never a game logo                                                                                                          |

An explicit refresh queries each selected eligible remote origin even when it
already has retained inventory. It requires an identifier-confirmed response,
keeps origin-local fallback on failure or an unconfirmed response, and merges
non-suppressed missing candidates additively. A confirmed empty response only
updates that origin's snapshot; it neither clears user uploads nor changes an
active cover, background placement, or active logo. ScreenScraper and LaunchBox
use the same identity-and-role suppression and owned-media reconciliation as the
other supported remote origins.

`rom_media.py` owns provider-media identity normalization and persisted per-origin
inventories. Its refresh exports remain the compatibility facade for existing
callers. `provider_media_refresh.py` owns bounded admission, suppression-aware
refresh, download, and locked publication. This is one policy path, not an
additional scanner or resolver.

`refresh_provider_owned_media` discovers provider-qualified stable candidates.
`handler/database/provider_media_inventory.py` owns both the candidate-keyed
reusable lookup and the all-active provider-origin inventory indexed by role.
The latter excludes uploads and includes retained rows absent from the current
snapshot, so it also counts grandfathered inventory. Each actual-origin snapshot
is retained completely. Normalization classifies an invalid candidate or role as
a role-local, non-URL failure and continues independent roles and origins.

Before I/O, `refresh_provider_media_inventories` aggregates all origins by role,
filters durable suppressions, lets matching active rows consume capacity, and
admits at most ten total provider identities for a ROM role. Selection is
role-wide and pseudo-random from the complete provider-qualified identity set,
using one refresh-local seed with an injectable chooser for controlled coverage.
Neither the seed nor provider transport URLs are persisted, returned, or logged. Explicit refresh responses return only role, provider, classified outcome and count. Media-only scans aggregate those same six outcome classes into durable scan statistics, so their terminal UI can explain added, present, suppressed, duplicate, missing-association, and provider-failure results without exposing provider URLs or IDs.
A role already above the cap is grandfathered: it receives no automatic new
identity and no automatic deletion. The standalone publisher applies the same
bounded role policy for direct refreshes.

Missing, non-suppressed admitted candidates are downloaded to staged owned
storage and reconciled under the existing ROM version lock. The locked
reconciliation reads the all-active role inventory again before publication, so
a concurrent refresh cannot exceed the cap; a now-present identity or filled
role leaves its staged output on the existing cleanup path. It also preserves
manually uploaded media, placements, selections, tombstones, and suppression.
The protected route returns the canonical detailed ROM only after every
candidate succeeds. Lookup, normalization, download, storage, and publication
failures return a retryable HTTP 409 detail that names the failed stage. Provider
transport errors are classified at lookup or download boundaries without
exposing transport internals. Snapshot persistence may advance the canonical ROM
version before an item fails, so retrying clients must reload that version. The
refresh never writes to the source library. Behavioral coverage and live-provider
evidence remain deferred until explicit post-UAT authorization.

Administrator UAT checks the same-ID assignment, a newly offered provider item,
a deliberately deleted URL-size alias, manual upload and cover preservation, a
retry after a transient failure, and the returned partial or error feedback. Do
not use the procedure to restore deleted provider media or access source paths.

#### DLC-owned manuals and media

`backend/endpoints/roms/pc_component_resources.py` exposes component resources
only below their resolved parent ROM: read routes require `roms.read` and
uploads, deletions, and placement changes require `roms.write`. The
`/{rom_id}/pc-components/{component_id}/manual` GET, POST, and DELETE routes
manage a DLC-owned PDF or Markdown manual; `/manual/content` streams only that
component's owned manual. The POST and DELETE operations require the component
`expected_version`, so a stale client cannot replace or remove the parent ROM's
manual or another DLC's manual.

The v2 DLC media navigation intentionally does not expose a manual tab. This is
a UI scope decision, not a storage migration: existing component manual paths,
files, and these compatibility routes remain intact, while the main-game manual
experience remains unchanged.

The same router lists, uploads, streams, deletes, places, and reorders
`RomComponentOwnedMedia` beneath `/media`. `overview` and `background` accept
image roles, while `soundtrack` accepts only soundtrack audio. The `surface`
field records independent ordered placements per component and surface, so a
DLC's selected overview, background, or soundtrack never aliases parent-ROM
media. `PUT /media/placements` replaces the complete ordered ID set for one
component-owned surface under the same `expected_version`; it rejects foreign,
missing, or stale placement members instead of changing a sibling DLC. Each
component image upload receives a collision-resistant owned path,
so retaining multiple gallery or screenshot rows cannot overwrite an earlier
file. Migration `0139_pc_component_owned_media_surfaces` adds the nullable
component `manual_path`, the placement surface, and the surface-specific
constraints/indexes needed for this separation.

`0145_preserve_original_cover_source` keeps a parent ROM's original legacy
cover paths and provider URL separate from an actively selected upload. A
cover upload therefore adds a candidate rather than replacing the source. The
selection mutation snapshots a reliable legacy source before changing the
active candidate and restores it if that candidate is deleted or the original
is selected. Rows that had already overwritten their source before the
migration are intentionally left empty when no reliable source remains.
Provider, scraper and upload cover candidates retain their own cover role,
including GIF and WebP source bytes. Selection uses those validated owned
bytes directly, so animation is not flattened into generated derivatives.

Original parent-ROM covers that predate the owned-media catalog are retired by
`DELETE /api/roms/{id}/media/cover/original`. The route requires ROM edit access
and the current `expected_version`. `ParentCoverMutationMixin` clears only the
retained original-source fields, preserving a separately selected upload, and
records URL-identity tombstones using the existing provider suppression rules.
Legacy cover downloads also honor those tombstones. Shared resource files are
retained rather than unlinked by this source-only operation, because an owned
candidate or another display surface may still reference them.

`pc_component_resource_support.py` centralizes upload role, extension, and MIME
validation. `handler/filesystem/pc_component_resources.py` writes accepted
manuals, images, and audio only into the ZockArchive-owned resource root.
`handler/database/pc_component_media_mutations.py` resolves the exact DLC,
applies version-checked manual, placement, and ordering mutations, and enforces
role-to-surface compatibility. The endpoint deletes a newly written owned file
when the guarded database mutation fails and removes replaced files only after
a successful commit. Response schemas stay in
`endpoints/responses/pc_component_media.py`; generic ROM handlers keep their
existing parent-media and provider behavior.

`DBRomsHandler` in `handler/database/roms_handler.py` composes its behavior
from mixins rather than being one monolith: `ParentCoverMutationMixin`
(cover selection), `PcComponentMediaMutationMixin` (legacy component-scoped
media helpers), and two mixin groups split further to stay under the
project's file-size gate:

- ROM-level owned media: `RomMediaMutationMixin` in `roms_media.py` (ROM
  owned-media upload/provider reconciliation, background-audio selection),
  `RomMediaPlacementMixin` in `roms_media_placements.py` (gallery-surface
  placement/deletion, the nullable active-logo pointer, and protected Hero-focus
  updates), `RomMediaSteamMixin` in `roms_media_steam.py`
  (Steam scan-time inventory reconciliation), `RomMediaCleanupMixin` in
  `roms_media_cleanup.py` (locked reference reads and the owned-media
  cleanup intent lifecycle).
  Cleanup recovery commits a retryable processing intent before touching a
  file. It then locks the scan slot, candidate ROM and intent, rechecks the
  current owner and references and removes the file while those locks remain
  held. That lock-only transaction is rolled back; a separate transaction
  records completion. An interrupted or failed completion retains the intent
  for an idempotent retry. Caller-owned sessions cannot run this multi-step
  cleanup; a changed intent owner aborts it before file access.
- PC component mutation: `RomComponentMutationMixin` in
  `roms_components.py` (metadata-candidate application, locally-reviewed
  media, component lookup), `RomComponentMediaMutationMixin` in
  `roms_components_media.py` (owned-media CRUD), `RomComponentProvider
MediaMixin` in `roms_components_provider_media.py` (provider import and
  scan-time dedup reconciliation), `RomComponentNoteMutationMixin` in
  `roms_components_notes.py` (component notes).

The public facade also composes focused catalog responsibilities from
`roms_core.py`, `roms_query_*.py`, `roms_mutations.py`, `roms_files_*.py` and
`roms_shared.py`. Those modules retain one SQLAlchemy/session contract while
separating lookup, filtering, mutation, file lifecycle and cache concerns.
The explicit metadata-unmatch retraction stays with ROM mutations so it shares
the assignment transaction that invalidates learned metadata context.

Owned Hero media may carry `focus_x` and `focus_y` as one optional complete pair
of percentage coordinates. The values belong to the owned Hero row rather than
to a ROM-wide display setting, so each selected image or WebM can preserve its
own composition. `PUT /api/roms/{id}/media/hero/focus` is the only mutation that
writes the pair: it requires `roms.write`, the current ROM version, and an active
Hero row owned by that ROM, then uses the locked placement handler and returns
the canonical detailed ROM. Partial pairs are rejected. Reset clears both values
through the same protected versioned mutation. The fields intentionally reserve
an integration point for a future automatic focus detector, but no automatic
detection writes or infers focus today.

### Background work, WebSockets and deployment

Activity uses `activity:user:{user_id}:{device_id}` with a 90-second TTL and
`activity:rom:{rom_id}` membership indices with a 120-second TTL. REST activity
projections and activity update/clear broadcasts recheck the current public ROM
lookup, including existence, before disclosing cached identities. The socket
clear path sends an identity-free `activity:invalidate` for a non-public or
deleted ROM; clients reload their authorized REST projection in response. The socket
namespace still broadcasts unrestricted activity to all connected clients,
including unauthenticated connections; it does not apply per-recipient hidden
ROM permissions. A visibility lookup and a broadcast are not atomic, so future
suppression requires a publication fence or equivalent coordination. Both
catalog correction and suppression guards remain closed.

RQ tasks are defined under backend/tasks/ and initialized by backend/startup.py, including scans, cleanup, provider updates, media cleanup, save-hash backfill and sync push/pull. /ws uses Socket.IO with Redis coordination for scan, activity, sync and admin log events; /netplay provides room, WebRTC and input relay events.

Netplay rooms are stored in the Redis hash `netplay:rooms`. Under a restricted
catalog policy, room listing, creation and joining check parseable positive game
IDs against the public ROM policy. The ID is supplied by the client, not bound
to a trusted ROM identity; default, malformed, missing and forged IDs cannot
establish visibility. Existing rooms and connections are retained. Suppression
must remain disabled until trusted binding, legacy rooms and in-flight policy
transitions are addressed. The ordinary unrestricted policy preserves existing
room behavior.

The retained Git-source Portainer contract is `examples/portainer-stack.yml`. It builds `docker/Dockerfile`, persists MariaDB, resources and Redis data, mounts `/romm/library` read-only, and mounts operator-owned assets and config as writable paths. Required Portainer secrets include `PGDP_DB_PASSWORD`, `PGDP_DB_ROOT_PASSWORD` and `PGDP_AUTH_SECRET_KEY`. The exact host paths are deployment-specific.

The independent image-only Portainer contract is `examples/portainer-release.yml`. It pulls a reviewed GHCR release image instead of building source and uses separate `ZA_*` variables. MariaDB, `za_resources`, Valkey, assets and configuration have named volumes by default. Only `ZA_LIBRARY_PATH` is required and mounted at `/romm/library:ro`; advanced operators may replace the assets or configuration volume with an explicit writable host path. The stack does not mount the Docker socket. These boundaries keep catalog, cache, managed resources, configuration, assets, and the source library under distinct ownership.

The image-only stack sets `REDIS_HOST=za-valkey` and `REDIS_PORT=6379`, selecting the external health-gated Valkey service instead of the image's internal fallback. The established application entrypoint remains responsible for waiting on its dependencies, applying Alembic migrations, and presenting browser first-user setup for an empty database. Portainer and Compose provide configuration and service dependency wiring; the application container owns migration and setup behavior; MariaDB, Valkey, named volumes, and operator bind mounts own durable state.

### Configuration and verification

env.template is the canonical environment list. backend/config/**init**.py loads database, Redis, auth, OIDC, provider, Steam language, scan, upload, sync and observability variables. ROMM_AUTH_SECRET_KEY is required at import time. Tests live in backend/tests and cross-dialect/storage checks are in backend/tools. The disposable Phase 34 runner keeps process orchestration in phase34.py, with teardown authority in phase34_cleanup.py and validated test selection/execution in phase34_execution.py. It verifies all labelled resources and every volume mounted by its verified containers before teardown, then runs `docker compose down --volumes` only with its generated `pgdp34-<token>` project. It re-inspects those known volume names after teardown, covering anonymous SQL and Redis image volumes without pruning or modifying any durable stack, and records that no project volumes remain. The Phase 63 lifecycle runner retains that concrete identity only for local target validation and cleanup. Its public receipt projection removes the generated token from all serialized strings and rejects residual token text before writing. It resolves reviewed Beta25 labels to repository digest references before Compose starts, and a changed label-to-digest mapping invalidates prior candidate evidence.

## Product display and retained identities

The API documentation title and visible log prefix use ZockArchive. Both the API
process and startup task process report Sentry releases as `za@<version>`. This
starts a new release-name series for release-based dashboards and comparisons;
the configured DSN, Sentry project, credentials and capture behavior are unchanged.
The logger remains `romm`, with the existing formatter configuration key `pgdp`,
Redis channels and admin-log transport. Product labels do not rename these
installation or integration identities.

`TINFOIL_WELCOME_MESSAGE` keeps its operator key and configured-value precedence.
Only its fallback welcome is ZockArchive Switch Library. Existing custom and
legacy-branded configured welcomes are not migrated. Configuration warnings and
broker connectivity guidance use the current product name; broker failures keep
their existing HTTP status and session-owner authorization rules.

WebRcade feed titles/descriptions, Kekatsu author metadata and the ES-DE scraper
display name use ZockArchive. Feed routes, serialization fields, scopes and
download URLs are unchanged. FPKGi synthetic title IDs retain the `ROMM` prefix
so related content stays grouped; Pegasus retains `x-romm-id` for round trips.
WebRcade artwork URLs still reference upstream RomM assets pending final supplied
artwork. Metadata-provider User-Agent strings and upstream endpoints retain their
provider-compatible identities. No stored library, operator configuration,
authentication, session, cache, schema or filesystem identifier is migrated.

### Owned identity-transition validation

The rebranding probe in backend/tools/phase38_probe.py composes the existing disposable SQL/Redis runner, snapshot fixtures, target labels and exact cleanup. Its source adapter requires the canonical Linux host, root, feature branch and planning markers plus an authenticated live GitHub numeric/node ID and exact current name/origin pair. Inherited database, Compose and disposable-target overrides fail closed. This adapter does not change CI repository authority. Backend defaults to every tracked SQL-profile CI shard; the affected profile is a fixed product-identity test list. Schema uses the existing upgrade/downgrade/re-upgrade and constraint checks. Focused local receipts do not fulfill the final complete dual-SQL CI requirement.

The installation proof uses a committed clean clone for the existing fresh-stack verifier. Populated validation builds the original and current Dockerfiles with unique local tags, then composes the existing production-stack adapter with the same labeled disposable SQL, Redis and owned resources. Synthetic account settings, catalog/mapping identities, schema, resource/source bytes and cache sentinels are compared as hashes before and after restart. Authentication, scoped denial and mapped downloads use actual HTTP. A generated blank cartridge is confined to the owned immutable source fixture; the full production image supplies the actual local EmulatorJS runtime for browser bootstrap. No production volume adoption or live Portainer access is part of this proof.

### SQL and complete-checkout CI contracts

The complete tracked backend test selection follows backend/pytest.ini patterns.
backend/tools/ci_test_profiles.py partitions that selection into disjoint SQL
and host profiles with an exact union. Missing required host suites or duplicate
selection fails before a runner starts. SQL shards retain all remaining tests,
including disposable-authority, installation-helper and cutover-verifier tests.

The four metadata, operator-documentation, publication and fresh-clone verifier
suites require the complete repository and host Git, Node24 and Docker Compose.
The required host-contracts job in pytest.yml runs them with Python3.13 on the
Actions host, without app dependencies or a database. Compose only renders
configuration; it does not create services. The SQL image and snapshot remain
narrow and never mount a Docker socket. Both the SQL runner and full rebranding
probe consume the same profile partition.

Host artifacts retain exact Git source manifests, complete all/SQL/host file
membership, prerequisite versions and per-file unittest counts/results. The final
cutover validator requires this successful current-source host proof plus all16
dual-SQL shards and three schema roundtrips. A missing host artifact, stale
source, changed membership or skipped suite cannot be classified as acceptance.
See docs/repository-cutover-verification.md for the receipt contract.

### Searched covers in the standard ROM edit dialog

The standard `PUT /api/roms/{id}` edit path catalogs submitted HTTPS cover
sources, including the Edit > Search cover > Apply flow. The endpoint defers
cover publication until the full form has been prepared. `edited_cover.py`
owns the persistence/error/cleanup boundary and prepares or reuses a candidate
by normalized provider URL; the existing provider
identity is retained when a matching catalog entry already exists.
`handler/filesystem/searched_cover.py` uses the existing validated streaming
cover downloader at a unique owned-media destination, preserving GIF, WebP and
APNG animation without overwriting legacy original-cover files.
`handler/database/edited_cover.py` performs the owner-version check, candidate
reconciliation, cover selection and remaining form update in one transaction.
A conflicting or failed edit removes only its newly staged file. Repeated Apply
reuses the candidate. Ordinary candidate selection changes references only;
it does not generate first-frame derivatives or write shared legacy cover paths.

Decomposition: the legacy ROM route module remains large. This change replaces
its cover-download branch with a narrow dispatch; source preparation, streaming
storage and transactional publication live in three focused modules. Extracting
the entire multi-provider edit route is a separate boundary and is not required
for this correction.

The resource handler delegates retained-cover resolution and original-source
suppression to `handler/filesystem/cover_lookup.py`. It invokes the original
handler instance, preserving its storage capabilities and size-specific path
lookup. This keeps both legacy modules below their pre-change line counts.

### Immutable download orders

Source-version evidence owns the full-file SHA-256 and block digests.
Preparation captures that evidence once and publishes it atomically without a
long-running database transaction. Manifest orders reference immutable evidence
through opaque entries, ranges and safe destinations. Delivery rechecks
manifest ownership, ROM visibility, source binding and each evidence block
before returning bytes; a mismatch makes the manifest stale.

`download_orders` is a user-scoped execution projection. Short entry locks are
the only cross-tab start claim. Attempt observations, durable facts and verified
facts remain separate, so retries cannot inflate completed totals. Browser
handles and local paths never cross the API boundary. An active claim remains
exclusive while its attempt records recent server-side activity. A claim that
passes the bounded inactivity window closes as a stale failed attempt and is
released atomically for the next sequence, without changing durable or
verified facts. Order response queries eagerly materialize the ROM, immutable
manifest plan, entries and attempts before their repository transaction
closes. This makes creation, reuse, listing and post-attempt responses stable
without extending a database session into the API layer.

An owner may dismiss an individual terminal order entry from history. A closed
native-browser handoff is also dismissible when its recorded outcome is unknown:
this hides the server-side handoff without asserting that the local browser file
completed. This only sets retained visibility metadata: it neither deletes
immutable source evidence nor contacts a browser download. Queued, active and
ordinary retryable failed entries remain in an active order so the immutable plan
can be resumed. Starting that manifest again restores any history-hidden entries
in its reused active order, preserving a complete manifest-to-order mapping. The
parent order is hidden only after every one of its entries is dismissed. The
existing order-wide clear operation uses the same retained visibility boundary
and likewise leaves active claims visible.

Order responses also include the already persisted ROM platform display name,
so the global queue can identify its game groups without a second ROM lookup or
any metadata fetch. Order-entry responses identify their plan entry with the manifest plan's public
UUID, never the internal foreign key. The frontend correlates that UUID with
the immutable manifest and uses the accompanying member public UUID to select
the native original-file URL. Persisted orders retain their internal
relationships, so existing orders resolve through the same public contract
without a data migration.

`endpoints/download_order_serialization.py` owns that order response projection
and the owner-plus-ROM-visibility lookup used by the order routes. The router
keeps mutation and HTTP coordination only, so visibility and dismissed-entry
filtering remain one reusable endpoint boundary.

### Intelligence review selections

Queue listing and shared visibility predicates live in `review_queries.py`;
`review_detail_queries.py` uses those same predicates for bounded case-detail
and daily-history reads. Both paths enforce the same visibility contract.
Current review status and status filters derive from authoritative manual
confirmation/retraction events, without waiting for asynchronous projection or
rewriting historical scan facts. Detail reads expose bounded stored provider
observations for the latest evaluation, with no new provider request and no
inferred search query.

Review reads join case identities to visible ROMs and platforms before counts or
pagination. A candidate's local learning-event references are resolved in a
batch; incomplete or hidden provenance fails closed for restricted users. Case
history retains a bounded detail page and exposes separately paginated UTC daily
counts. A compacted observation retains its identity, timestamp, model version
and count, but its former diagnostic details are unavailable. The daily counts
are scan evaluations, not independent learning labels or model-quality scores.

A selection lives in this installation's database and belongs to one actor. A
filter-wide selection is materialized in short, low-priority transactions;
individual selection and per-page exclusions accept at most 100 IDs per request.
The client receives an opaque selection ID and a preview of at most ten names,
not the selected dataset. Selection creation records canonical filters and a
digest of effective permissions. Preview and confirmation check current case
authority, relevant pending diagnostics and recovery acknowledgements, membership
and case revisions. Global generation and outbox changes alone do not invalidate
an explicit selection. Filter-wide selections additionally detect new matches;
unprojected work that could enter the filter remains pending until projected.
The worker repeats authority and permission checks between
bounded chunks and records conflicts. Apply and undo lock the affected case
rows in ID order before checking revisions and changing reservations. Conditional
undo only clears the same selection's reservation when the case revision is
unchanged. Reservations never
create training events or alter ROM identity. The projection's unavailable
historical diagnostic counter is distinct from pending recovery and cannot be
reconstructed from a newer checkpoint.

When an outbox enqueue fails, its recovery digest covers the bounded facts
stored in the scan item's checkpoint, not the larger normal outbox payload.
Recovery requires that digest and attempt to still match; missing or overwritten
checkpoint facts remain unavailable rather than being reconstructed speculatively.

Bounded transient review facts follow the scan decision through unidentified
ROM reconstruction and the ORM instance returned by the final scan merge. The
identification completion retains these facts in its task-local binding and
transfers them to the same ROM identity immediately before recording, including
after media reloads. The canonical game checkpoint carries the small recovery
copy and sends the full bounded facts to the outbox. A confirmed candidate-free
lookup remains distinct from unavailable learning or diagnostic state.

The worker shares the existing low-priority scheduled diagnostic task, not the
scanner's owned-writer transaction. Its one-minute schedule and 100-case chunks
are operational throughput limits, not a large-library capacity guarantee. Both
selection and detailed per-observation identity rows remain durable; long-term
storage sizing and 100,000/500,000-case behavior require separate measurement.
Later work owns scan-quality cohorts, model comparison, offline training and
model management; none of those interfaces or numbers are implied by the queue.

Operator workflow and limitations: [Intelligence review operations](INTELLIGENCE_REVIEW_OPERATIONS.md).

### Mapping-bound hierarchical inventory

A folder inventory is private to the authenticated actor and storage mapping.
The scan page submits its completed run and generation with the selected mapping-relative scope. Admission checks actor, mapping revision, scope and generation; the worker revalidates source evidence and catalog ownership before publication. Existing overlapping game entries are protected rather than automatically split. Historical ROM files may use mapping-relative paths; each plausible interpretation is checked against selected candidates. A flat ROM scanned through a narrowed handler can also have a file path of `.`; it resolves to the uniquely mapped ROM source only when its filename matches that source. Inventory and ownership rejections are reported as blocked source decisions rather than a lost worker. Conflicting paths are recorded as bounded, mapping-relative operation items under the scan write fence and returned only through the authorized operation result. Independent candidates are not blocked by unrelated historical file paths. Each inventory call is bounded to 2,048 observations, 1,000 work items and listing pages of 256. These limits do not establish throughput, and an incomplete inventory is not a missing-game census. The read-only filesystem cannot provide an atomic snapshot. Reversible legacy correction and contextual learning remain separate follow-ups, and local folder decisions are not community evidence.
Its persisted run and per-directory work items carry the mapping binding,
revision, classifier version and an expiring continuation generation. Listing,
classification, child traversal and freshness coverage advance in bounded pages;
quota exhaustion, unreadable evidence and unresolved structure remain incomplete.
The active-run admission limit counts only capabilities with the current mapping
binding, revision, classifier version and decision watermark. Invalidated runs
remain subject to the persistent row quota and expiration cleanup; they cannot
be resumed or published using stale decisions.
The review response distinguishes the number of listed entries from freshness
coverage: during revalidation it reports validated or deferred directories and
the fixed directory total. A listing count alone does not measure that work.
Pending responses also expose the next bounded work phase and continuation
generation. The generation is a checkpoint, not a percentage or file count.
Classifier version changes invalidate old inventory runs and baselines. Local
decisions remain stored but their evidence is not reusable across versions;
operators must refresh the inventory and confirm affected folders again.
The implementation uses the storage read context and never modifies archive files.
Embedded soundtrack cover reads resolve persisted logical paths relative to the active mapped handler root before opening the read-only source. Paths outside that root are rejected. Soundtrack uploads and deletes remain denied by the external read-only policy; if a future descriptor is writable, their legacy file path still fails closed until ROM locking, filesystem publication and rollback are coordinated.
Inventory checks performed inside a scan transaction pass that transaction to
the storage read context, including first-use marks. This retains the attempt
fence on the same database connection while mapping revision, root health and
inventory authority are rechecked, avoiding a nested lock on the execution slot.

Platform-qualified independent cartridge files may form collection candidates.
The inventory recognises the existing GB, GBC, GBA, NES, SNES, N64, NDS, 3DS,
Genesis, Master System and Game Gear cartridge extensions. ZIP and 7z sources on
those platforms remain indivisible scanner files; archive members are not split.
A container holding a single independent cartridge yields the file identity,
while grouped game evidence keeps its existing group boundary.
An explicitly qualified installer or disc image is accepted at the platform root
only when it is the sole observed entry. Descriptor groups,
PS3 game markers and PC installer payloads are treated conservatively as grouped
games; multiple complete, disjoint descriptor groups in one directory produce
separate advisory `grouped` candidates carrying the descriptor path and their
explicit source filenames. Overlaps and unobserved members stay unresolved.
When disjoint descriptor groups share a file-only folder with additional files,
the inventory asks for a local decision instead of guessing whether they are one
game. An explicit single-game choice retains the entire folder as one candidate;
the decision is reused only while its observed evidence remains unchanged.
A scanner consumer must explicitly support grouped identities before publishing
these candidates. The preview applies the same file and group-member selection
as the scanner. Directory-only PC and PS3 containers can be confirmed as
collections; direct unclassified game or installer evidence remains guarded.
Other ambiguous cases require a local choice. A choice for a directory with
children starts as provisional and becomes reusable only after its complete
observed subtree has passed bounded validation. A changed subtree, changed mapping
or revoked choice cannot be used as the same confirmed decision. A new decision
event invalidates the mapping-bound inventory conservatively, including pages
whose previously traversed parent is no longer in the current page. Folder paths and
local choices are not community evidence.

Deferring a structural case excludes its entire subtree only from the current
inventory capability. Exclusion advances in bounded pages and survives scan
continuation; independently classified siblings can still be validated and
scanned. A completed capability with deferred work covers only its admitted
scope and never authorizes missing-game reconciliation. A fresh inventory
revisits the deferred structure; deferral is not a reusable classification.
An independently verified PS3 game marker makes a neutral parent traversable
when another child is deferred; PC installer and descriptor grouping rules
still take precedence. Already validated choices cannot be deferred through
the review panel, but remain revocable there, including confirmed file-only
folders. Revocation revalidates the same mapping-bound evidence and ancestors.
If a partial ancestor remains ambiguous, an explicit collection decision resumes
that same inventory instead of discarding its exclusions. Its directory choice
remains provisional until a later complete inventory validates the full tree.

The `scan-folder-review` API requires `tasks.run`. Each inventory capability is
bound to its actor, active mapping revision, scope, classifier and generation.
An inventory request advances only bounded work and returns paged review cases
and candidate pages; a file scope inventories its parent and retains the selected
file for scan admission. Structural commands require the case fingerprint and
revalidate its listing and observed ancestors before persisting a local choice.
Directory choices remain provisional until a later inventory validates their
subtrees. A per-actor request-key ledger makes retries idempotent and rejects key
reuse with another payload. Revalidation checkpoints at most 16 directory pages
per command, and a `pending` response requires repeating the identical command
and key to continue. The ledger admits at most 1,000 keys per actor and removes
up to 100 keys bound to expired or removed inventories on each new admission.
Keys remain replayable while their inventory is valid. A changed decision
invalidates the preview, so the client starts another inventory. Identity and
region conflicts are explicitly reported as not evaluated, not cleared by a
structural decision. The paged checks do not make a changing filesystem atomic.

ROM source identity uses the platform and a SHA-256 digest of the complete
logical `fs_path` and `fs_name` pair. The database enforces this identity while
allowing equal filenames in different folders. Hierarchical scan candidates retain
their mapped parent path for insertion, reassociation and retained-identity
recovery. Scoped scans persist file paths with the logical mapping prefix while
reading through the narrower descriptor, retaining existing file identities
when an older relative spelling matches. Switch package subfolders with an
explicit update marker are categorized separately from other game packages.
A nested candidate with no persisted files is reconciled before its result can
be reused; optional post-scan media work starts after file publication.
Normal ORM writes derive the digest from the pair, and supported bulk identity updates include it in the
same statement. Name-only lookup omits ambiguous matches rather than choosing
one for legacy recovery. Downgrading the schema is refused while a platform
contains duplicate filenames because the earlier constraint cannot represent
those rows. A digest collision fails closed at the uniqueness constraint.

The `scan_folder_conflicts` helper compares full mapping-relative candidate
paths with existing ROM sources and file memberships. A uniquely matching ROM
can be rescanned; ancestor, descendant and mixed-ownership overlaps remain
conflicts. Ambiguous historical mappings fail closed. Catalog rows and files
are read in bounded pages; the complete walk currently runs within one call,
so large catalogs can still require substantial time. Mapped-scan admission and
the per-game transaction guard use the helper. The mapped path does not perform
missing-game reconciliation.

A completed inventory records advisory candidate evidence, not an atomic NAS
snapshot or permission to reconcile missing games. A consumer must perform its
publication fence and authorization checks before scan writes. Even an unchanged
baseline needs bounded freshness coverage of every observed directory and relevant
file; absent a recursive change journal this can require a full sequence of small
listings. Expired persisted state is removed in bounded batches. A mapped-scan
worker stores its inventory continuation in the operation checkpoint before
platform scanning; supplied snapshots are checked against actor, mapping,
revision and selected directory scope. The review flow is provided separately.

The `scan_folder_publication` helpers can validate a complete, actor-bound run
for an exact scope, resolve a candidate through bounded inventory pages and
recheck that candidate's
ancestors and observed subtree under the same actor, mapping and generation. It
rejects changed decisions or evidence and reads directories and listings in
bounded pages; checking a very large game can still take a long transaction.
The recheck does not independently establish candidate
membership or eliminate source changes after the check. Mapped-scan candidate
transactions use both membership and revalidation checks. Verified independent
descriptor groups retain their source members and are checked for overlapping
catalog ownership; their descriptors are read again at publication. Mapped scans
process at most 256 candidates at a time and record their next cursor after the
batch; the legacy unpaged adapter remains limited to 2048 candidates.
Explicit one-file scans use an inventory of the containing directory and
restrict the operation to the admitted file or its unique verified descriptor
group; a supplied preview token is validated against that directory and
selection. Admission checks an exactly admitted file with a secure file stat, while directory
scopes continue to require directory resolution. The worker independently binds
and revalidates the same inventory authority before publication.
Previous completed whole-scope scans may supply a baseline for unchanged candidate reuse.
A reused folder decision is exposed for review only after its current inventory
state allows revalidation and revocation; pending expansion does not expose a
stale revoke action. Fingerprint and mapping checks still apply to every change.
New collection-promotion commands require catalog deletion permission and return
HTTP 409 with `collection_correction_unavailable`: the existing promotion removes
the parent and cannot restore it. Previously accepted commands remain blocked by
the worker until a separate reversible correction workflow can preserve and
restore the parent safely. Permission is rechecked before idempotent replay.
Mapped scans do not implicitly rebind missing
legacy ROMs or reconcile firmware while a folder snapshot is active. Media-only
and retry operations use the same per-game folder authority. Recovery checks
the recorded mapping and inventory generation, resumes at the last completed
page and rechecks completed games before skipping them. A crash before a game's
result checkpoint can repeat that game's work. Pending PC quick decisions and
description retries are reconstructed after their sources are revalidated,
including descriptions for non-Windows and single-file games. Older result
records do not carry that retry marker.
Skipped game results also retain a marker when that game's retry is pending.
Recovery resolves current catalog ownership for the admitted path again, so a
game inserted after inventory creation must match its recorded ID and incarnation.

Scan publication reserves the same logical source key as catalog source changes,
and the physical directory key when available, before locking ROM rows. A
candidate retains its loaded row values and incarnation across asynchronous work.
Each participating transaction re-reads that evidence after acquiring the source
reservation; changed, removed, or newly occupied identities stop the scan with
a conflict. A successful scan transaction advances its own evidence only after
commit, while rollback leaves the preceding evidence in place. This also covers
the non-folder identification lifecycle, including its completion callback.
Folder scans additionally revalidate the admitted mapping and inventory. Resume
collects all reusable entries in one transaction, reserves their logical and
physical source identities in sorted order, then rechecks each loaded ROM and
source before reusing its checkpoint. A
reassociation reserves the old and new logical identities and the stored
physical identity together, then checks the previously loaded row values.
Every description retry requires a stored game result matching its operation,
mapping, revision, path, ROM ID and incarnation. Current inventory ownership
alone is not provenance; older checkpoints without that identity fail closed.
Source changes, including accompanying ROM metadata, and catalog removal use
shared platform and local writer scopes so distinct identities need not contend
on those scopes. A selected-file scan with an existing platform reuses that
platform instead of rewriting shared platform metadata. A path-scoped scan does
not perform platform-wide missing detection, because it cannot establish that
the platform itself is absent. Completion and retained-identity locking reads
avoid eager platform joins so MariaDB does not acquire an unintended exclusive
platform lock.
Single-file to folder promotion also reserves the old and proposed logical
source identities and any stored physical identity before locking the ROM row.
Its owned transaction uses READ COMMITTED; caller-owned transactions must already
satisfy the source fence contract. After waiting, it rejects a changed or missing
source and an occupied destination, allowing the caller to restore moved files.
The filesystem move precedes this transaction and is not protected by the source
reservation. A scan can observe that intermediate filesystem state; compensation
is best effort and does not establish crash-safe or full filesystem coordination.
Other writers and platform-wide changes retain their existing broader
reservations. Non-folder reassociation and description publication have been exercised
in isolated flows with simulated scan bindings. These checks do not establish
complete catalog protection, and the existing correction guards remain closed.

**Scan execution boundaries:** Platform inventory and per-ROM task orchestration live in `scan_platform_inventory.py` and `scan_platform_rom_task.py`. Folder preparation recovery and worker lease, socket and completion handling live in `scan_operation_preparation_recovery.py` and `scan_operation_worker_lifecycle.py`; the existing checkpoint and worker modules retain their entry points.

**Save/state owned file updates:** Save and state creation and replacement, their screenshot updates, and the watcher and push-pull save uploads hold the owned-writer reservation, lock the platform before the ROM and recheck platform identity and asset ownership, then couple file publication with the database transaction. A known rollback restores the previous owned bytes (or removes a newly published file); an uncertain commit retains the published bytes and API callers receive an explicit unknown-outcome response. Sync-tracking updates remain a separate subsequent transaction. This is compensation, not a crash-recovery journal: process or host failure between file publication and database acknowledgement requires reconciliation. External writers that do not participate in the owned-writer reservation are outside this coordination.

Save/state content and the optional screenshot commit separately. Save upload cleanup of obsolete paths and slot-autocleanup files uses a subsequent transaction: it holds the owned-writer reservation, rechecks references across users, commits row deletions first and rechecks canonical resource files in a fresh transaction, holding platform and ROM locks through deletion. An uncertain commit or crash can leave orphaned files for reconciliation.

Save cleanup and both sync directions resolve each file using the existing canonical-resource-first, legacy-asset-fallback rule; cleanup compares references in the same resolved storage root. A save upload followed by failed cleanup reports that the upload was already committed. Concurrent owned API writes return a retryable busy response.

When a save upload replaces a legacy asset at the same relative path as its new resource file, cleanup records the prior storage root and file identity before publication. It preserves the old bytes if another save has the same stored path or the file has changed before cleanup.

Canonical save/state writes reject another user targeting the same ROM, emulator and filename; state uploads reject an existing same-name row for a different emulator. Legacy asset paths have no cross-host path fence and are retained during automatic cleanup; reconciliation may be required. The generic save handler accepts arbitrary ROM/path pairs, so global path uniqueness is not established.
