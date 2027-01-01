# Catalog visibility and transaction boundaries

This is an inventory of the current implementation, not a claim that correction is safe. No catalog suppression or correction is activated by this document. Unknown or unprotected paths are closed to the future correction until individually covered and verified. ORM metadata is the current schema reference; deployed migration and database constraints must also be checked before enabling a correction.

## Ownership and deletion

| Tables / model source | Owning ROM resolution and deletion boundary |
| --- | --- |
| `roms` (`rom/_aggregate.py`) | `id` is the owner. `revision` is a ROM version, not a complete catalog revision. |
| `rom_files`, `track_meta`, `rom_local_background_audio` (`rom/_file.py`) | `rom_id`; track also references `rom_files.id`, local audio references a file. Both parents must agree. FKs cascade. |
| `roms_metadata`, `roms_facets` (`rom/_metadata.py`) | Primary key `rom_id`, cascades. |
| `rom_notes`, `rom_user` (`rom/_social.py`) | `rom_id`, also user ownership; both ROM and user FKs cascade. |
| `collections_roms`, `virtual_collection_roms` (`collection.py`) | `rom_id`, associations cascade with ROM and collection. Collection-wide deletion affects every member. Smart collection membership is computed. |
| `screenshots`, `saves`, `states` (`assets.py`) | `rom_id`, user-owned; screenshots cascade, saves and states can retain an identity with `rom_id` set null. Save backups are additional descendants. |
| `rom_owned_media`, `rom_owned_media_placements`, `rom_owned_media_selection_states`, `rom_owned_background_audio` (`rom/_owned_media.py`) | `rom_id`; placements and audio additionally reference owned media. Cascades do not preserve external bytes. |
| `rom_components` and manifest members, metadata, local media, owned media, notes and owned media placements (`rom/_component.py`, `pc_component_owned_media_placement.py`) | Resolve `component_id` through `rom_components.rom_id`; placement additionally references owned media. Descendants cascade; component media selection references may be set null. |
| `rom_source_directory_identities` (`rom/_source_identity.py`) | `rom_id`, cascade. Mapping identity and mapping revision remain distinct from ROM revision. |
| `sibling_roms` (`rom/_shared.py`) | Both `rom_id` and `sibling_rom_id` are owners. Inventory incoming as well as outgoing links; model columns have no declared ROM FKs. |
| Operational references (`play_session.py`, `save_backup.py`, `download_manifest.py`, `download_transfer.py`, `download_archive_set.py`, `catalog_lifecycle.py`, `metadata_learning.py`, `metadata_catalog.py`, `pc_automation.py`, `intelligence_review.py`, `rom_version_transition.py`, `owned_media_cleanup.py`) | Direct `rom_id` or nullable reference, with CASCADE or SET NULL depending on model. These histories and jobs require individual preservation or explicit exclusion before correction. |

## Reader inventory

Public list and search start at `roms_query_filters.get_roms_query` and `roms_query_results.get_roms_scalar`, `with_char_index`, `get_rom_id_index`, `get_rom_count`; `za_roms_loading.with_details` and `with_simple_details` independently build selects. `roms_core.get_rom`, `get_rom_simple`, `get_roms_by_ids`, `get_files_for_roms` and `get_siblings_for_roms` are ID and relation access paths. Public callers include `endpoints/roms/listing.py`, `endpoints/roms/media.py:_visible_rom`, manual and component resource endpoints. Asset content, saves, states, screenshots, downloads and manifests also require owner visibility checks, including pre-existing IDs and tokens; `download_manifest_creation.create_manifest` and `_create_manifest` are independent evidence consumers.

`collections_handler.with_roms`, `_attach_covers`, `get_virtual_collection_rom_ids`, `build_smart_collection_query` and `get_smart_collection_members` expose membership or covers. `stats_handler.get_roms_count`, `get_saves_count`, `get_states_count`, `get_screenshots_count`, `get_total_filesize`, `get_platform_filesize`, `get_metadata_coverage_by_platform` and `get_region_breakdown_by_platform` are independent aggregates. Existing `_exclude_hidden` is a user hidden-platform policy, not a correction visibility contract. `roms_files_sync.get_music_tracks` and `get_music_facet` are additional aggregate readers.

Privileged evidence readers must retain access to physical entries: `roms_query_results.get_roms_by_fs_name`, `get_roms_by_filesystem_identity`, `scan_folder_conflicts.inspect_folder_conflicts`, and scan inventory/publication and lifecycle recovery. Authorization must be explicit at the caller, not inferred from a default flag. This inventory identifies entry families, not proof that every endpoint is covered; alternate routes, direct SQL and cached manifests remain unsupported until audited and tested. A future visibility transition must fail closed if any relevant reader lacks coverage.

## Dormant visibility integration

`catalog_visibility.public_catalog_predicate` currently returns SQL true and
is applied in `RomQueryFiltersMixin.get_roms_query` and `RomCoreMixin.get_rom`,
`get_rom_simple`, and `get_roms_by_ids`. The two source lookup methods
`RomQueryResultsMixin.get_roms_by_fs_name` and
`get_roms_by_filesystem_identity` explicitly use the physical predicate, also
SQL true. Neither predicate authorizes an operation. The coverage guard always
raises; a future suppression implementation must call it before activation and
replace it only after proving all public paths and cached resources safe.

An isolated SQLite probe invoked the three ID handlers and list query builder
using their normal decorators, with a temporary synthetic predicate. It replaced
the session's scalar projection with IDs, so it does not establish full ORM
hydration or HTTP authorization. Default and injected ID filtering passed.
Search, count, collection, download, asset, scan, cached and HTTP entry points
were not independently exercised and remain unsupported for activation. Even
the exercised paths require full integration verification before activation.

## Writers and transaction owners

`@begin_session` methods own a transaction when invoked without a supplied session; a supplied session belongs to its caller. The fence must remain held through the caller's commit or rollback, not just a helper return. These current paths do not collectively guarantee such a fence:

| Writer | Affected owners / operations |
| --- | --- |
| `roms_core.add_rom`; `roms_query_results.update_rom`, `update_manual_description`, `update_pc_component_manual_description`, `apply_description_patch` | ROM ID, or component's ROM; merge/update and component changes. Some paths lock ROM or component, not every related writer. |
| `roms_query_indexes.convert_rom_to_folder`, `delete_rom`, `bulk_mark_present`, `mark_missing_roms`, `add_rom_user`, `update_rom_user`, `add_rom_file`, `_apply_scanned_rom_file` | Owner from ROM ID or persisted user/file; bulk SQL and merge, including track assignment. Bulk operations need all affected IDs before mutation. |
| `collections_handler.update_collection`, `add_roms_to_collection`, `remove_roms_from_collection`, `delete_collection`, `refresh_smart_collection` | Union of old and new member ROM IDs, including collection deletion cascades. Bulk inserts and deletes bypass ORM relationship hooks. |
| `roms_files_sync.delete_rom_file`, `create_rom_note`, `update_rom_note`, `delete_rom_note` | File or note's persisted ROM owner, not solely a caller-supplied ID. |
| `roms_components_notes.create_pc_component_note`, `update_pc_component_note`, `delete_pc_component_note` | Component's ROM ID; resolve under transaction. |
| `roms_media.replace_local_background_audio`, `replace_owned_background_audio`, `create_owned_upload_media`, `reconcile_provider_owned_media`; `roms_media_placements` setters/deletion; `roms_media_steam.reconcile_steam_owned_media_inventory` | ROM ID, including media and file owners on reassignment. Some lock the ROM, but file operations and other writers have separate lifetimes. |
| `catalog_lifecycle_handler.remove_from_catalog`, `reconnect_retained_identity`, cleanup claim/completion | ROM and retained identity; deletes associations and ROM, retains selected saves/states/sessions, schedules filesystem cleanup. It is not a reversible correction. |
| `scan_folder_publication`, `scan_folder_write_guard`, `scan_collection_finalize` and scan workers | Mapping revision and all affected ROM IDs. Scan publication and legacy promotion are separate operations; legacy deletion is not authorized for correction. |
| Asset, save/state, backup, play-session, transfer, component, media cleanup, provider, and background job handlers | Resolve owners from persisted rows and both old/new owners for reassignment. Their complete write paths and transaction boundaries remain unverified and therefore unsupported for correction. |

## Required follow-up contract

Every supported insert, update, delete and reassignment, including indirect and bulk writes, must acquire a transaction-owned database fence for every affected ROM before reading mutable evidence or changing relationships. Lock owners in ascending ROM ID order; include old and new owner for reassignment and both sibling endpoints. Insertions must participate even when no child row exists, otherwise a phantom invalidates a snapshot. Resolve owner under the same transaction and revalidate after lock acquisition. Roll back on conflict; any retry must be bounded and restart the whole transaction. Collection-wide and scan operations require an enumerated, stable owner set or must block correction.

MariaDB/MySQL and PostgreSQL are supported application databases, but the exact isolation, row-lock and deadlock semantics of each deployment must be verified with isolated concurrency probes. SQLite or a local-only lock is not evidence for those engines. `owned_writer_domain` uses local flock and coordinates only cooperating local writers; it is not a cross-host transaction fence. A read-only digest or parent timestamp cannot prevent phantom inserts. Filesystem state and database state are not one atomic transaction; source NAS access remains read-only.

The second assignment must bind preview to verified mapping/source revision and a complete catalog snapshot/fence, enforce permissions and explicit confirmation, reject stale or unsupported evidence, preserve the original aggregate and history, record idempotent progress and safely resume or roll back. Undo must detect later writes to every affected owner and refuse unsafe restoration. No transfer of user or game data is justified solely by a folder name. Multi-disc and ambiguous identities stay protected. These are requirements, not capabilities established by this inventory.

## Dormant ROM transaction fence

`catalog_rom_fence.lock_catalog_roms` requires an active, clean session, takes
existing ROM IDs in sorted order with `FOR UPDATE NOWAIT`, and holds those locks
until transaction end. Missing owners fail closed. For direct relation rows,
`lock_catalog_relation_owners` reads all supplied owner columns, locks their
union with new owners, then rechecks the row with a current locking read. Both
sibling ends must be supplied. Indirect component/file chains, nullable owners,
collection-wide stable membership, and ambiguous owner sets remain unsupported
until a domain resolver and its concurrent behavior are verified. Caller must
roll back on any exception, including NOWAIT/deadlock; a bounded retry restarts
the complete transaction, never just a failed statement. This primitive cannot
prevent uncooperative writes. `require_catalog_correction_fence_coverage`
always rejects correction.

The API accepts READ COMMITTED only, PostgreSQL >= 9.5, MySQL >= 8.0, and
MariaDB >= 10.3. These are syntax gates, not proof for every version. SQL
scalar current locking reads after the fence avoid a stale earlier snapshot;
ORM identity-map objects and pre-fence evidence must not be reused. Per-table
evidence and insert serialization require every relevant writer to participate.
REPEATABLE READ is rejected even where locking reads may be current.

Isolated SQLAlchemy two-session probes using the actual fence and synthetic ROM
table passed on PostgreSQL 16.15 and MariaDB 11.3.2 at READ COMMITTED: ordered
owners, NOWAIT contention, release after commit and rollback, and current scalar
evidence following an earlier read. REPEATABLE READ was rejected. MySQL was not
available locally, no MySQL result is claimed. No actual application writer,
indirect resolver, per-table evidence, transaction restart or production
configuration was proven here; all remain correction blockers.

## ROM and scan writer integration assessment

The application engine in `base_handler.py` does not set an isolation level.
`begin_session` also accepts caller-owned sessions that may already contain
changes. Calling the evidence fence unconditionally in those writers would
reject supported transactions, including a MariaDB REPEATABLE READ default.
No such integration was made. A blocking parent lock for writers could be
separate from the stricter evidence fence, but existing ownership, ordering,
autoflush and retry contracts must be established before installing one.

`add_rom` delegates to `merge_rom_with_scan_version_tracking`, which locks an
existing ROM but has no parent row to lock for a new ROM. `update_rom` and
`remove_from_catalog` already lock their existing ROM; `delete_rom` issues a
direct DELETE. `persist_completed_identity` locks its existing ROM and then
its identity, but cross-owner identity conflicts and creation remain separate.
The scan write fence locks the execution slot and operation, not a complete
catalog owner set. Scan publication, bulk writers and indirect relationships
remain unintegrated and cannot be assumed to share a consistent lock order.

A temporary PostgreSQL 16 probe held the actual ROM fence in one session and
called the actual decorated `RomQueryIndexesMixin.delete_rom` in another, using
a synthetic ORM ROM table. The DELETE waited and failed at an explicitly set
300 ms lock timeout; after holder commit or rollback, a fresh writer deleted
the row. This also held when the writer used REPEATABLE READ. The probe did not
use the complete application schema or concurrent insert, update, scan,
lifecycle or source identity paths, and does not establish their safety. No
writer was newly integrated; the coverage guard continues to reject correction.


## Single-owner scan reconciliation locks

`sync_rom_files` and `sync_rom_components` take a blocking ROM row lock before
reading related records. The lock lasts until the caller-owned transaction ends.
The helper does not change the session isolation or reject pending ORM changes;
it suppresses autoflush only for the locking read. A missing owner retains the
prior behavior. These locks participate in the same parent row fence as the
correction primitive, but do not establish correction coverage. In particular,
a prior REPEATABLE READ snapshot, other child writers, multi-owner changes, scan
operation lock ordering, and filesystem publication remain unresolved. A future
correction must account for those before activation and keep the scan operation
and mapping lock order consistent.

An isolated PostgreSQL 16 probe called each actual decorated reconciliation
method with empty synthetic child tables. A READ COMMITTED correction holder
blocked a REPEATABLE READ writer until its 300 ms local timeout, and each method
then succeeded following either holder commit or rollback. This proves lock
contention for those entry points, not data reconciliation, application schema,
nonempty children, caller-owned dirty state, MariaDB, MySQL or scan publication.
No real catalog, NAS, or external services were used.


The same empty-child reconciliation probe passed on isolated MariaDB 11.3.2
at READ COMMITTED, using a one-second local lock timeout. A separate MariaDB
probe invoked the actual decorated `add_rom_user` with a synthetic ROM and
user-relation table: the parent fence blocked it until timeout, and the call
succeeded after holder commit and rollback. Both probes use synthetic schemas;
no populated relationship, prior snapshot, MySQL or production setup is proven.
`add_rom_user` now obtains the same blocking parent lock before merge. The
separate `update_rom_user` can affect sibling owners, and `add_rom_file` can
merge an existing file with a different old owner; neither is completely covered
by these single-owner locks and both remain correction blockers.

`add_rom_file` locks the explicit owner for new rows with no assigned ID. An
isolated MariaDB 11.3.2 READ COMMITTED probe invoked the actual decorated method
with a synthetic file table: contention blocked the insert, then commit and
rollback released it. Existing-ID merge and relationship-only ownership remain
uncovered, as do other file mutation paths and populated metadata.

## Explicit-owner note writes

`create_rom_note`, `delete_rom_note`, and `update_rom_note` restricted to
title, content, public status and tags acquire the blocking parent ROM lock
before their insert or owner-filtered delete, retaining it through transaction
completion. A MariaDB 11.3.2 READ COMMITTED probe invoked the actual decorated
methods, including the content-only update, with synthetic ROM and note tables. Each timed out against a held fence
and succeeded after both holder commit and rollback. The temporary database was
removed. The probe does not establish full schema, prior snapshot, PostgreSQL,
MySQL, cascades or ownership reassignment behavior. `update_rom_note` accepts
arbitrary fields, including a potential owner change; updates outside those four
content fields remain unsupported.
Collection-wide mutation, RomUser sibling updates, existing file merge/delete,
TrackMeta alternate writers, bulk operations and indirect cascades remain
uncovered. None may be relied upon for correction; the guard remains closed.

Before the collection fence was introduced, add/remove took a collection timestamp write after membership SQL,
while replacement takes the collection row first. Locking only the ROM IDs in
one path would introduce a different lock order without covering replacement,
deletion, cascades, or new members; collection fencing needs one coordinated
owner-set and collection-lock protocol. Existing-ID file merge and note owner
reassignment likewise need current persisted owner revalidation and sorted
old/new locks. These remain blockers, not implied coverage.

### Collection mutation ordering assessment

The collection handler now acquires candidate ROM locks in ascending order,
then the collection lock, and rechecks the current membership before add,
remove, replacement or deletion. Relationship merges take the same owner fence.
A changed set raises a typed conflict. Handler-owned calls restart the whole
transaction at most twice; supplied sessions are never committed or retried by
the handler and must be rolled back by their owner. Pending ORM changes prevent
the membership fence. Unrelated user-deletion cascades, externally acquired
locks and other catalog writers remain unverified.

An isolated PostgreSQL 16 READ COMMITTED probe used the actual decorated add,
remove, replacement and delete methods with populated synthetic membership.
Each waited for an owner lock, timed out, and then succeeded after both commit
and rollback by the holder; successful mutations were committed. The probe
replaced final response hydration and used a minimal schema. It did not prove
MySQL, MariaDB, full schema or user cascades. A separate interleaving inserted
another member between candidate discovery and locking: replacement raised the
typed conflict and the caller-owned session retained transaction ownership
until explicit rollback. Automatic handler-owned retry is not independently
verified by this probe.

Before the collection fence was introduced, the collection endpoints called `update_collection`, `add_roms_to_collection`,
`remove_roms_from_collection` and `delete_collection` in separate handler-owned
transactions. The same handlers also accept caller-owned sessions. Replacement
updates the collection row before deleting memberships; add and remove mutate
memberships before updating that row. `add_collection` can also merge ORM
relationships. Catalog lifecycle deletion locks a ROM before deleting its
memberships, while user and collection deletion can cascade membership removal.
Those paths do not share a proven collection and ROM lock order.

Locking ROMs only in add/remove would introduce a cycle with replacement. A
ROM-first replacement must enumerate the old and requested owners, lock them,
then lock the collection and revalidate its current membership. A changed set
requires rollback and a bounded restart of the entire transaction. The current
session decorator does not provide that restart for caller-owned transactions.
An additional global collection lock does not solve this by itself: a caller
may already hold a ROM lock before entering a handler, and a collection writer
holding the global lock can wait for that ROM while the caller waits for the
global lock. Safe use would require every affected transaction entry point and
cascade to take a portable transaction-owned global lock before any ROM lock.
No such portable lock or complete entry-point coverage has been established.
The handler integration above addresses the collection-side ordering. Correction
remains blocked by the unverified paths and database cases identified above.

## Media, asset and component writer assessment

An additional isolated PostgreSQL 16 synthetic probe ran actual ORM merge
inserts for Save, State and Screenshot with an explicit `rom_id` in separate
sessions. Each waited on the ROM owner lock and then inserted and committed
after the lock holder committed and, separately, rolled back. Command:
`ROMM_BASE_PATH=<entfernt> ROMM_AUTH_SECRET_KEY=<entfernt> ROMM_DB_DRIVER=<entfernt> DB_HOST=<entfernt> DB_USER=<entfernt> DB_PASSWD=<entfernt> PYTHONPATH=backend PYTHONWARNINGS=ignore .venv/bin/python "$TMPDIR/asset_merge_probe.py"`.
The temporary probe used an isolated PostgreSQL container and minimal schema;
the container has been removed. Existing-ID merges, explicit ORM relationship
assignment and other dialects were not established by this probe.

Component manifest category, component metadata, local media, owned-media CRUD,
provider media, manuals and component placement writers now acquire the parent
ROM lock before resolving the component. A populated PostgreSQL 16 probe used
the actual manifest-category handler and ORM entity: it timed out against the
owner lock and committed successfully after holder commit and rollback. Other
component entry points, previously established repeatable-read snapshots,
MySQL, MariaDB and filesystem effects remain unverified. The lock does not
make stale ORM reads current.

Save, state and screenshot merge, update and delete paths now lock persisted
and proposed ROM owners and recheck the relation under the same transaction;
missing-mark operations lock their explicit owner. The PostgreSQL 16 synthetic
two-session probe invoked actual populated delete and owner-change handlers.
Holding either old or new owner caused a timeout; after holder commit or
rollback the mutation succeeded and committed. Update response hydration was
substituted, and the schema was minimal. Merge, null-owner races, full schema,
filesystem publication, MySQL and MariaDB remain unverified. These results do
not establish component or owned-media coverage.

Before the asset owner fence above, component note create, update and delete acquired the explicit ROM lock before
resolving the component, then filter the component by the supplied ROM. New
screenshots with an explicit ROM ID acquire that lock before merge; existing-ID
merge is excluded because its old owner can differ. Missing-screenshot marking
locks the explicit owner before selecting and updating rows. These locks do not
change filesystem ownership and remain held through transaction completion.

Owned-media replacement, upload, reconciliation and placement operations invoke
`RomCoreMixin._get_locked_owned_media_rom`, which locks the ROM before loading
related rows. Local background audio uses `_get_locked_local_background_audio_rom`
with the same parent-first order. These existing helpers are not independently
proven here. Component notes acquire ROM before component, but other component
writers (`roms_components`, `roms_components_media`,
`roms_components_provider_media`, and `pc_component_media_mutations`) require
an ordering audit before relying on this protocol. Before the asset fence above,
Screenshot update, delete and existing-ID merge, Save and State merge/update/delete, backup, asset filesystem
publication, owned-media cleanup and Steam reconciliation remain unsupported.
Caller-owned transactions with earlier locks, stale snapshots or pending changes
also require examination; correction remains closed by its coverage guard.

On isolated PostgreSQL 16, actual decorated screenshot creation and component
note update/delete calls encountered a 300 ms lock timeout against a held fence,
then completed after holder commit and rollback. Screenshot insertion was
flushed; the note component resolver was substituted to return no component, so
no note row was changed. The synthetic schema is not the application schema.
Component note creation, populated component changes, screenshot marking,
deletion, filesystem effects, MariaDB and MySQL remain unverified. The temporary
probe does not establish safety for correction or cover other writers.


## File owner and source identity rechecks

The blocking writer helper takes existing ROM IDs in sorted order without
changing isolation. Direct file update, delete and existing-ID merge read the
candidate owner, lock the old and proposed owners, then re-read the file using
a current locking read. A changed owner raises `CatalogFenceUnavailable`; the
caller must roll back its transaction. Pending ORM changes are rejected, not
flushed. A merge with a supplied but absent file ID is rejected; all inventoried
non-test add-file callers supply new objects without IDs. A loaded ROM
relationship must name a persisted ID. Track metadata and concurrent file
creation with explicit IDs remain separate cases.

On isolated PostgreSQL 16 READ COMMITTED with populated synthetic ROM and file
tables, the actual decorated update, delete and merge paths blocked on the
held old or new owner, then succeeded after holder commit and rollback. Writer
rollback restored data. In a concurrent owner-change probe, delete detected
the changed owner and aborted. ORM relationship state, full application schema,
MySQL, MariaDB, prior snapshots and caller-owned locks are not established by
these probes.

Source rebind reads a candidate owner, takes the ROM lock, then rechecks the
identity using a current locking read. This removes the local identity-to-ROM
ordering inversion with completed-identity persistence. Both precheck a bound
folder scan before ROM locking and reject pending changes. PostgreSQL 16
synthetic probes observed contention, holder commit/rollback release, an
identity-owner change rejected during rebind, and insertion rollback for
persistence. The downstream ROM update in the rebind probe was substituted;
scan/mapping hooks, cross-platform identity creation, platform scope locks and
repeatable-read evidence were not proven. These still block correction.


## Guarded scan mapping scope

Mapping lifecycle changes lock platform, active roots, then mappings. A
PostgreSQL synthetic two-session probe invoked the actual `get_mapping(lock=True)`
and lifecycle loader in the old opposing order: mapping-first waited for the
platform while lifecycle held that platform and waited for the mapping.

For a bound folder guard, `checked_scan_write` now takes the scan operation
locks, platform, active roots, and mapping before folder revalidation or later
ROM writes. The mapping platform and revision are rechecked under its lock.
Nested validation is reentrant and the scope marker is cleared at transaction
end. Pending ORM changes before scope acquisition are rejected. Existing SQL
locks held by a caller before entering the scan cannot be inferred here.

Synthetic PostgreSQL 16 and MariaDB 11.3.2 probes invoked actual
`checked_scan_write` and mapping lifecycle loader: the scan waited for platform
before taking mapping, and scope markers cleared after commit and rollback.
The scan-operation check and folder revalidation were substituted; this is not
an end-to-end scan, NAS or application-schema proof. Existing snapshot-based
conflict queries under REPEATABLE READ, non-scan writers, earlier SQL locks and
source identity root scope remain unverified and block correction activation.


## Track owner and scan isolation checks

Track insert, update and delete now resolve both the file and track owners,
lock their ROM union in order, and recheck both rows with current locking reads.
Unflushed changes, mismatched owners and owner changes passed as tag values
raise a conflict. PostgreSQL 16 and MariaDB 11.3.2 probes invoked actual
decorated upsert/delete with populated synthetic rows and an empty track row:
the held parent blocked update, delete and insert; after holder commit or
rollback each succeeded, and writer rollback restored the prior data. A
PostgreSQL race changed both owners while delete waited; the recheck rejected
the operation. Full media publication and filesystem effects were not tested.

A handler-owned folder scan session sets READ COMMITTED before its first SQL;
the two owned scan-output publication sessions use the same setup. Other
application sessions retain their configured default. A caller-owned folder
scan session is never changed and is rejected if its isolation is not READ
COMMITTED. An isolated MariaDB 11.3.2 probe of the actual session decorator
confirmed owned scan RC, rejection of a caller-owned RR session, and unchanged
engine default RR. Its scan-operation and folder checks used substitutes; it
does not verify complete scan execution or prior locks in an RC caller session.

An additional connected MariaDB 11.3.2 synthetic probe invoked the actual
session decorator, scan attempt/slot check, scope preparation, folder guard,
conflict inspection and populated file reconciliation. It committed removal of
a synthetic stale file; an overlapping child blocked the same writer, and a
caller-owned REPEATABLE READ session was rejected with the file unchanged.
The inventory candidate admission, filesystem revalidation and MappingReadContext
were substituted; real inventory, NAS access and full production schemas were
not exercised.
Command: `PYTHONWARNINGS=ignore PYTHONPYCACHEPREFIX=/tmp/za-94-pycache
.venv/bin/python /tmp/za94-connected-scan.py`. The isolated MariaDB container
was removed; the temporary probe is not a permanent regression test.


## Platform and scan-batch writer coordination

`catalog_platform_fence` locks existing platform rows in ascending order and
tracks them until transaction completion. ROM merge, update, source identity
rebind/persist and catalog removal/reconnect take platform scope before ROM and
recheck current ROM platform. Scan media batches acquire platform scopes and
known ROM IDs in order before their existing media-reference locks; the
existing finalization path supplies its additional parent ID without invoking
promotion in the probes. Pending changes are permitted only when their required
platform scope is already held and the target ROM is not dirty. Other
pre-existing caller SQL locks cannot be inferred and remain unsupported.

The synthetic PostgreSQL 16 and MariaDB 11.3.2 sibling probe called the actual
`update_rom_user` and `add_rom` merge implementation concurrently in both
directions. A populated provider-group change waited for sibling selection;
the reverse also waited. Holder commit/rollback and writer rollback passed.
The normal session decorator and merge implementation were used, while the
full ROM hydration decorator was substituted with a simple projection. Commands:
`PYTHONPATH=backend PYTHONWARNINGS=ignore PYTHONPYCACHEPREFIX=/tmp/za-94-pycache
.venv/bin/python /tmp/za94-sibling-merge-probe.py` and the corresponding
`/tmp/za94-sibling-merge-maria.py`. These temporary probes used synthetic
schemas and isolated database containers.

Other PostgreSQL probes invoked actual `update_rom` with old and new platform
contention, and actual catalog removal with populated ROM, file and save rows.
Rollback restored the rows; removal's retained-identity and cleanup helpers
were substituted. The add-ROM insertion probe substituted broad response
hydration. A synthetic MariaDB and PostgreSQL non-promotion media batch probe
exercised actual batch and guarded file reconciliation, successful commit,
rollback after an injected failure, and waiting against a platform holder.
Media references, storage, inventory admission and filesystem revalidation
were substituted. MariaDB also observed ordered generic additional ROM locks;
no promotion was executed. Full application schemas, source-root identity
scope, public and non-scan writers, previously held locks, MySQL and complete
filesystem publication remain unverified and prohibit correction activation.


## Shared storage-root identity scope

Source identity persist and rebind lock the candidate platform, the shared
storage root and then the ROM; they recheck the ROM platform before reading or
writing the identity. The scope tracks ordered acquisitions until transaction
completion and rejects incompatible new platform/root ordering. This covers
cooperating writers only; arbitrary locks already held by callers cannot be
inferred. Missing roots or changed owners fail closed.

Isolated populated PostgreSQL 16 and MariaDB 11.3.2 probes used actual
`persist_completed_identity` and `rebind_missing_source_identity` entry points
with two platforms sharing one root and source identity. The second writer
waited in both orders; holder commit and rollback produced at most one owner,
and rebind rollback preserved its original ROM. Rebind ROM update was
substituted. Ordering violations and outer rollback cleanup were also checked.
Commands: `PYTHONWARNINGS=ignore PYTHONPYCACHEPREFIX=/tmp/za-94-pycache
.venv/bin/python /tmp/za94-shared-root.py` and the corresponding
`/tmp/za94-shared-root-pg.py`. These temporary probes use synthetic schemas,
not a complete application database. The non-promotion MariaDB batch probe
was repeated successfully with the root registration in place.

Full application schema, actual NAS/inventory/media, MySQL, arbitrary previously
held caller locks and remaining uncoordinated writers remain unverified. The
correction-coverage guard must remain closed.


## Platform bulk writers

Platform deletion coordinates with mapping lifecycle in platform, active
root, mapping and ROM order before its existing delete. Missing-platform
reconciliation locks selected platforms, reads their current values again and
locks affected ROMs before marking them missing. Its candidate platform set
is still the original scoped query, not a global insertion census.

Populated isolated PostgreSQL 16 and MariaDB 11.3.2 probes invoked both real
decorated handlers. Each waited for a platform holder that then committed or
rolled back, completed its existing operation, and separately restored its
rows on writer rollback. The process-level writer domain was substituted to
observe database contention, and these schemas contained only the exercised
platform, root, mapping and ROM columns. Commands: `PYTHONWARNINGS=ignore
PYTHONPYCACHEPREFIX=/tmp/za-94-pycache .venv/bin/python
/tmp/za94-platform-bulk-probe.py <isolated-database-url>`. Full cascade graphs
and unrelated caller-held locks were not covered. SQL ordering within a bulk
current read remains dependent on the database query plan; correction stays
disabled until the complete lock contract is verified.
