# Phase 55: Verification

**Verified:** 2026-12-01
**Status:** Ready for human UAT

## Job binding

This verification belongs to **Job ID `261201-9250`**. Its authoritative
mapping is `.planning/ki-run/261201-9250.json`, which binds the job to this
Phase 55 directory. The Phase Context, wave plans, per-plan summaries, and
this verification document are the required GSD lifecycle evidence.

## Implementation evidence

- The cleanup key now scopes each owned cleanup intent to a retained identity
  removal generation. Existing durable intents keep their original keys and
  states; there is no migration or data rewrite.
- The current cleanup claim lease and expected intent-version fencing is
  unchanged. A stale worker cannot complete or fail a newly claimed intent.
- The scan path was inspected from inventory construction through missing-state
  sync and identification. It preserves exact mapping-aware logical identity
  and unique complete-hash reassociation. It does not merge based on a title or
  serial.
- The frontend already removes only committed response items and treats any
  failed item as failure feedback. No UI contract change was required.
- Standard folder-download attachments now stream one ZIP64 response from the
  existing manifest preflight capabilities. The producer queue is bounded to
  eight 256-KiB chunks, retains mapping boundary checks and writes no full
  archive file to cache or RAM.
- Folder-source selections, including one selected member, retain their stored
  relative destinations. Genuine single-file components remain on their direct
  raw member route. Streaming attachments reject range requests because there
  is no fixed archive length; raw member ranges are unchanged.
- API proxy response buffering remains disabled, and every locale accurately
  says the standard folder ZIP preserves paths and must be extracted.

## Permitted checks

| Check | Result |
| --- | --- |
| `trunk fmt` and `trunk check` on changed backend/doc files | Passed |
| `frontend/npm run typecheck` | Passed |
| `frontend/npm run build` | Passed with pre-existing CSS/dependency warnings |
| Locale parity and ordering checks | Passed |
| Browser/manual UAT | Not run, reserved for the human dev environment |
| Automated tests | Not added or run, deferred by pre-UAT policy |

## Invariants reviewed

- Repeated removal after reconnect produces a new cleanup generation instead
  of a duplicate-key error.
- The resource source is still read-only. Cleanup addresses only ZA-owned
  resource paths and retains lease/version fencing.
- Save, state, and play-session retention/reconnect remains in the same locked
  lifecycle transaction.
- Exact scan exclusion remains transactional and optional.
- Ambiguous catalog entries are not auto-merged. Existing production duplicates
  need a separate evidence-backed preview before any operator action.
- Streaming ZIP output has no whole-archive server cache, full-memory buffer,
  content-length claim or resumable range promise. Existing descriptor access
  is closed after successful delivery, failure or client cancellation.

## Post-UAT regression work

After explicit human acceptance, add and run focused isolated lifecycle cases
for pending, processing, completed, failed, retry, concurrent removal, stale
worker fencing, and rename/rescan identity retention. Also add and run the
requested isolated sparse >4-GB folder ZIP proof, extraction/hash/path checks,
first-byte while source reading continues, client abort, source change,
permissions, expired manifest, partial selection and raw single-file cases.
Full regression remains the responsibility of the ki-run acceptance workflow.
