# Phase 96 prerequisite and caller inventory

## Isolated prerequisite

The orchestrator ran `bash "$TMPDIR/za-real-precheck.sh"` before Wave 1.
It initialized isolated PostgreSQL 16 with the actual ZA Alembic schema;
`SELECT 1`, two synthetic ROM rows, and two distinct physical stat identities
with two ROM associations passed. The temporary resources were removed. This
did not execute a scan or create a storage root or mapping. MariaDB and MySQL
were not checked. No shared catalog or NAS was used. The original temporary
script is the execution artifact; no resolved environment values are recorded.

## Actual entry points and ownership

* `scan_metadata_pipeline` calls `add_rom` for initial publication;
  `scan_metadata_finalize` calls `merge_scan_rom` for later publication.
  `merge_scan_rom` acquires platform and ROM locks and delegates to `add_rom`
  in its session. Detached scan state reaches `session.merge` after locking.
* `roms_core.add_rom` locks platform scopes for inserts or the ROM's platform
  and ROM for updates before `merge_rom_with_scan_version_tracking`. Its
  transaction is owned by `begin_session`, unless a caller supplies a session.
* `scan_mapping_identity_recovery` calls the separately decorated source
  rebind function; direct mapping rebind also calls `update_rom` separately.
  `persist_completed_identity` runs its own decorated transaction when no
  session is supplied. Both physical identity operations use platform, root,
  owner ROM, and identity row locks, but no lock exists for an absent identity.
* `scan_operation_worker` validates retry evidence before dispatch. Finalization
  and publication occur later, so this check alone is not current evidence at
  publication. `scan_operation_checkpoint` delegates completed-game work to
  `finalize_completed_game`.
* Logical uniqueness is `(platform_id, fs_source_key)` in `roms`; the key is
  derived from path and name. Physical uniqueness is `(storage_root_id,
  device, inode)` in `rom_source_directory_identities`, with one identity per
  ROM. The latter can be absent before completion.

The current platform and storage-root locks are exclusive and serialize
different sources sharing those scopes. In addition, `begin_session` wraps
most writer handlers in the checkout-wide local `owned_writer_domain` flock.
That is not a cross-host fence and can prevent independent local writers from
progressing. A source-specific fence alone does not remove this contention.
PostgreSQL transaction advisory locks and a safe
cross-engine alternative need an explicit shared contract before any existing
lock can be removed. Current reads after waiting and stale detached data remain
unresolved. Both correction and suppression guards remain closed.
