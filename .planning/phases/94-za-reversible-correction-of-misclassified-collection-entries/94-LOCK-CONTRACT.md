# Catalog transaction and lock contract

The owner authorized unification of the affected transaction and lock paths.
This contract guides completion of the existing seven plans; it does not
authorize correction or suppression. The coverage guards remain closed until
all relevant paths and databases have been demonstrated.

## Order and ownership

At the outer transaction boundary, acquire scan execution slot and operation
locks first when a scan context is present, then platform, active storage roots
and mapping rows in that order, then any required platform identity-scope lock,
then existing ROM owners in ascending ID order, then collection IDs in ascending
order, then dependent rows. A path must never enter a scan or mapping fence
after taking a ROM lock, or acquire an additional lower ROM ID later. Audit
all nested callers and commit/flush hooks before adopting this order; any
incompatible path must be moved to the outer boundary rather than silently
inverting it. No local flock provides cross-host database serialization.

The transaction owner keeps locks until commit or rollback. The
`begin_session` decorator accepts caller-owned sessions: a nested handler
must not commit, roll back, change isolation or secretly retry those sessions.
It returns a typed retry/conflict to the owner, who rolls back the complete unit
of work. A bounded full retry is permitted only at an owning entry point with
a fresh transaction and no unreconciled external side effects. Do not flush
pending unrelated changes merely to acquire locks; identify owners and acquire
the fence before mutation. For supplied sessions whose earlier locks or pending
changes cannot satisfy the contract, propagate an explicit conflict instead of
claiming coverage. Inventory and adapt their actual outer callers.

ROM creation has no existing row to lock. Serialize competing creation and
source rebind at the existing mapping/source identity and uniqueness boundary,
then lock an existing resolved owner before updates. Verify races against
creation, deletion and scan publication; do not infer protection from an ID
that does not yet exist.

The earlier mapping-first scan and identity-before-ROM rebind findings were
addressed in phase execution. The current scan outer scope acquires platform,
active roots and mappings before folder validation; rechecks reuse this scope.
Source-identity persist/rebind take platform and shared storage-root scope before
ROM and identity revalidation. Hooks still call `check_folder_write` on flush
and commit. These descriptions are not proof that every indirect caller or
pre-existing external lock is compatible: retain the scoped probe limitations
in `94-BOUNDARIES.md` and audit actual callers before enabling correction.

## Collection and owner changes

For `add_collection`, `update_collection`, `add_roms_to_collection`,
`remove_roms_from_collection`, `delete_collection`, relevant smart
collection refresh and lifecycle/user-delete cascades, enumerate candidate
old and requested ROM IDs without trusting this read as evidence. Lock their
union in ascending order, lock the collection, and re-read the membership with
a current locking read. If it differs from the candidate set, roll back and
restart the whole transaction; never add a newly discovered ROM lock out of
order. Empty sets still lock the collection. Apply the same order to competing
insertions and deletion cascades, or keep the coverage guard closed. Prove that
no transaction can enter with a collection lock already held before ROMs.

For file, note, user, screenshot, save, state and indirect media/component
owner changes, obtain a candidate old owner, combine it with every proposed
new owner, lock sorted ROM IDs, then current-lock and re-read the owning row
and every indirect link. A changed, missing or ambiguous chain aborts the
transaction. Sibling operations include both ends and updates of related
users. New relations also take the owner lock, so a concurrent insert cannot
appear between protected evidence and mutation.

## Snapshot and real entry points

The current strict evidence helper requires READ COMMITTED and a clean active
session. MySQL/MariaDB REPEATABLE READ can retain an earlier consistent-read
snapshot after the ROM lock is acquired. Evidence therefore uses current
locking reads after the fence, or a new appropriately isolated transaction
without an earlier snapshot; ORM identity-map objects and cached pre-fence
values are not evidence. Explicitly gate dialect/version/isolation and fail
closed when the method is not proven. Writer-side blocking locks do not by
themselves prove evidence freshness.

The following real entry families have been integrated to varying extents and
must be audited and verified for the follow-up, not assumed complete merely
because a helper is present: `roms_core.add_rom`,
`roms_query_indexes` ROM/user/file methods, `roms_mutations` file and track
methods, `roms_files_sync.delete_rom_file` and note methods,
`rom_source_identity_handler`, `catalog_lifecycle_handler`, scan
publication, the collection methods above, `screenshots_handler`,
`saves_handler`, `states_handler`, and owned-media/component writers.
Include old/new owners, populated relations, bulk and caller-owned sessions.
For visibility cover real list, ID, search, collections, stats, asset and
download entry points, including cached resources; keep scan and recovery
physical access explicit. Predicate activation is prohibited until every
relevant entry point and guard is wired and demonstrated.

Run isolated synthetic two-session probes against each actual writer, with
the holder fence in one session and the ordinary writer entry point in the
other. Demonstrate contention, commit, rollback, timeout and full retry,
owner-set change and collection/scan lock order. Probe PostgreSQL, MySQL and
MariaDB independently, including earlier snapshots; unavailable versions or
entry points remain unverified. Exercise real visibility routes and counts
with a synthetic policy; a helper-only probe does not establish route coverage.
No real catalog, NAS, provider, browser, deployment or new permanent tests.

## Existing evidence and limits

Retain the observed wave evidence in `WAVE-1-CHECKS.md` through
`WAVE-7-CHECKS.md`, `94-BOUNDARIES.md` and `94-VERIFICATION.md`. The
existing PostgreSQL and MariaDB primitive and selected-writer probes include
populated collection, asset, cascade, source-evidence and cleanup cases, but
use synthetic partial schemas and sometimes substitute dependencies. They do
not prove all indirect writes, all entry points, cross-host filesystem safety
or MySQL. Recent quick summaries include concrete per-case limits; the
follow-up contract identifies the committed foundation and remaining risks.
Repeat only failed, open or invalidated cases and record the actual revision.
