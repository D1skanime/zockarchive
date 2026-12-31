# Contract for a future reversible catalog correction

This is a handoff, not permission or an implementation of correction. Both
coverage guards reject activation. The future assignment must close and verify
each boundary below before enabling suppression or mutating an existing record.
The protected catalog and source filesystem have not been changed by this work.

## Transaction and evidence

`lock_catalog_roms` requires a clean active READ COMMITTED transaction on an
admitted PostgreSQL, MariaDB or MySQL version, locks positive existing ROM IDs
individually in ascending order using NOWAIT, and holds them until commit or
rollback. Its version checks are syntax gates, not proof of all versions.
`lock_catalog_relation_owners` supports only direct non-null owners and
rechecks the relation using a locking read. Existing participating writers use
`lock_catalog_writer_rom`, a blocking row lock without changing their current
isolation. These helpers serialize only cooperating transactions. They do not
stop direct SQL, unfenced writers, stale ORM identity-map values or changes to
external files. On contention, deadlock or evidence mismatch, roll back and, if
appropriate, retry the entire operation with a bounded policy. Resolve and
revalidate all old and new owners in the same transaction; lock both sibling
ends and enumerate stable bulk membership. A pre-lock snapshot is not evidence.
Do not reuse previously loaded ORM objects; use current reads after the lock.

The follow-up must retain the fail-closed guards until all participating readers,
writers, background jobs, bulk operations and deployment dialects are audited
and observed against realistic schemas. It must establish a viable isolation
contract for actual callers, including MySQL/MariaDB REPEATABLE READ, and prove
correctness against inserts where no child row yet exists. See
`94-BOUNDARIES.md` for the path-level inventory and unresolved ownership cases.

## Evidence and limits

| Evidence | Scope and limitation |
| --- | --- |
| Wave 2 | SQLite synthetic predicate reaches list query and three direct-ID handler methods with substituted ID projection. No full hydration or HTTP authorization. |
| Wave 3 | PostgreSQL 16.15 and MariaDB 11.3.2 synthetic parent/relation tables: ordered locks, NOWAIT contention, commit/rollback release, current scalar after prior read at READ COMMITTED; REPEATABLE READ rejected by correction helper. |
| Wave 4 | Actual decorated scan file/component sync on PostgreSQL 16 and MariaDB 11.3.2, and explicit-owner file insertion and ROM-user creation on MariaDB; synthetic schemas, empty children. PostgreSQL sync writer used REPEATABLE READ, without a proven earlier snapshot. |
| Wave 5 | MariaDB 11.3.2 actual note creation, content-only update and deletion blocked against a fence and completed after release. Synthetic ROM/note tables. |
| Wave 6 | PostgreSQL 16 actual screenshot insert and component note update/delete lock contention; component resolver returned no component, so no populated note mutation was established. |
| Wave 7 | PostgreSQL 16 Alpine, READ COMMITTED, actual decorated note create, content-only update and delete against synthetic populated ROM/note tables: each timed out against the held fence and then succeeded after both commit and rollback. Temporary script `$TMPDIR/za94-plan7-note-pg.py`; synthetic models replace production ORM tables, not a complete schema or HTTP test. |

MySQL has not been probed. No result proves all admitted versions, full schema,
concurrent prior snapshots on the writer side, lifecycle lock ordering, retries,
filesystem consistency or all entry points. The list/ID predicate is currently
SQL true, and physical source lookup explicitly remains physical. Search, count,
collection, download, assets, cached manifests, privileged scan and HTTP
authorization lack a full synthetic visibility integration proof. Shared
hydration also serves writers and is not a visibility boundary. The guards are
not wired into a nonexistent suppression operation and cannot protect a future
implementation unless that implementation explicitly invokes them.

The exact still-open write families include ROM/user/file reassignment and
existing-file merge, bulk scan and collection membership changes, notes with
arbitrary owner updates, TrackMeta alternate writers, sibling links, source
identity and lifecycle recovery, populated component notes, screenshot update,
delete and missing marking, saves, states, backups, provider/component media,
cleanup, indirect cascades, jobs and filesystem publication. Other unlisted
paths must be discovered before activation; this list is not exhaustive.

## Required follow-up behavior

1. Preview is authorized and binds the original aggregate, mapping/source
   revision and complete locked catalog evidence. Show uniquely identified
   children, existing individual titles, unresolved conflicts and multidisc
   groups without transferring data based only on names.
2. Require explicit confirmation and revalidate authorization, revisions,
   source evidence and every affected owner immediately before publication;
   stale, ambiguous or unsupported evidence fails closed and requires a new
   preview. A read-only NAS is not an atomic filesystem snapshot.
3. Preserve the old entry, metadata, media, user associations and history in a
   durable recoverable form. Reuse uniquely identified existing titles; do not
   activate the legacy destructive promotion path. Specify transactional
   boundaries and compensate external filesystem effects safely.
4. Define durable idempotency keys, per-item progress, cancellation, crash and
   partial-failure recovery. Duplicate requests must not duplicate titles or
   user data. Recovery must reacquire fences and revalidate evidence.
5. Undo must restore the prior aggregate and history only when all affected
   identities and later changes can be checked safely; otherwise refuse and
   report the conflict. Confirm permissions separately for execution and undo.
6. Verify on isolated, populated cases with a collection, two child games, an
   existing title, ambiguous conflict and multidisc case. Cover all relevant
   public and privileged reads, real participating writers, simultaneous writes,
   transaction rollback/restart and each supported database/isolation. Actual
   user data correction requires separate authorization.

Folder-context learning and a trained candidate remain later assignments.
