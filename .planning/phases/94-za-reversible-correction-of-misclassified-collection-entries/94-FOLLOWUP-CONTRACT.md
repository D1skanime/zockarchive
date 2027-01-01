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

## Implemented foundation at `eec6f312e`

The earlier wave inventory is historical: it must not be read as saying that
all file merges, collection changes or asset mutations are still unfenced.
Actual participating paths now include ordered platform/root and source-identity
scopes, ROM lifecycle and scan publication; collection membership and selected
user, note, file, track and owner changes; save, state, screenshot, device,
backup and play-history paths; selected component and media writers; and source
evidence claim/publication/failure. See `94-BOUNDARIES.md`, the later quick
summaries and `94-VERIFICATION.md` for exactly which entry points and cases were
exercised. Public list/ID, collection, sibling, manifest, music and play-history
paths have selected predicate wiring. Physical scan/recovery reads remain
explicitly separate; the current public predicate remains SQL true.

Representative populated evidence, all synthetic and bounded:

| Evidence | Scope and limitations |
| --- | --- |
| Waves 1–7 and `94-BOUNDARIES.md` | PostgreSQL 16/MariaDB 11.3 selected real writers, owner locks and commit/rollback probes; substituted dependencies and partial schemas are recorded per probe. |
| Quick `270101-14i`, `270101-1i4`, `270101-1f3` | PostgreSQL user/device cascades, play-history, backup and note owner checks with contention and rollback. Production schema, all callers and MariaDB are not established by those checks. |
| Quick `270101-1eq` | Real source-evidence entry points against populated PostgreSQL; MariaDB repeatable-read prior snapshot and unguarded-folder scan context for the claim path. Local flock and parts of the schema were substituted. |
| Quick `270101-1ov`, `270101-1p4`, `270101-20z` | Selected cleanup/upload transaction and filesystem paths, including real temporary bytes, commit failures and concurrency. Cross-host canonical save cleanup was exercised on PostgreSQL and MariaDB; legacy asset-file deletion is deliberately suspended where a global path fence is absent. |
| Visibility quicks `270101-0tv`, `270101-18f`, `270101-2m4` | Selected sibling, music and play-history projections with synthetic visibility rules and partial substitutes; no exhaustive production HTTP or cache proof. |

These records do not prove complete visibility or writer coverage, every lock
order, full application schema, all prior snapshots or every supported engine.
MySQL has not been independently probed. The coverage guards still reject and
have no current correction caller; the follow-up must explicitly invoke them
only after completing the required audit and evidence. No result authorizes
enabling either guard or treating a local flock as a cross-host fence.

Foreign sessions retain their owner, isolation and rollback responsibility;
earlier locks, pending ORM state and unsupported repeatable-read snapshots must
be rejected or explicitly accounted for. A current locking read, not a loaded
ORM object or pre-fence snapshot, establishes evidence. The temporary upload
backup is not a durable crash journal: process/host interruption or lost commit
acknowledgement can require reconciliation. Database and filesystem remain
separate. Cleanup may leave an unreferenced file after an interrupted commit or
failed finalization; ambiguous legacy asset paths are deliberately retained and
can accumulate orphans. Never infer global path uniqueness from a ROM fence.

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
