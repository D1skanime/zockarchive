# Phase 56 continuation: regular-file integrity decision

**Date:** 2026-12-02
**Scope:** Regular local and NAS files in the existing mapped manifest attachment path.

## What the current mapping can prove

The mapped read boundary authorizes a relative path and can reopen a regular
file. It has no evidenced generation, snapshot, chunk-version or content-addressed
reopen capability. Device, inode, size and mtime are observations made at capture
or open time. They are useful diagnostics and may reject an obvious mismatch, but
they are not proof that a later read contains captured bytes. No NAS snapshot
assumption is introduced.

## Alternatives

| Alternative | Integrity result | Cost and waiting | Why it is or is not selected |
|---|---|---|---|
| Persist a complete ZIP | Exact immutable resume | Full archive disk and creation wait | Rejected, violates D-08. |
| Require a storage-issued reopenable generation | Exact source-generation resume | Requires a proven mapping/storage capability | Retained as an optional optimization only. No current implementation may claim it exists. |
| Rehash every complete source before each resume | Detects every later source mutation | Re-reads prior gigabytes before an offset resume | Rejected, violates D-08. |
| Persist SHA-256 for fixed source chunks at manifest capture, reread and verify each chunk immediately before emitting it | Every emitted source byte is checked against the captured archive representation; a changed requested chunk fails before its bytes are emitted | One manifest-capture scan, bounded chunk-sized read amplification at range boundaries, no archive cache | Selected for regular local/NAS files. |

## Selected contract and its boundary

At manifest capture, the existing mandatory whole-member read calculates
fixed-size SHA-256 block digests, CRC32 and member SHA-256 from the same input
buffers. The selected 4 MiB block bounds one verified delivery buffer while
avoiding a NAS read for each small range request. The database persists an explicit algorithm/revision, block size,
member association, ordinal, exact block length and digest. The archive ETag
commits to the deterministic ZIP layout and complete ordered block index. This
is a verified logical download version, not a claim that a local path, inode,
mtime or NAS share is an immutable storage generation.

A resumed range resolves only intersecting data blocks. Before emitting source
bytes, the delivery worker opens the current authorized member descriptor, reads
the entire associated block into a bounded buffer, verifies its length and
SHA-256, then emits only the requested slice from that same buffer. It never
emits unverified bytes and never rereads a mutable source after verification to
obtain output. It closes the descriptor before the next block or member. A
missing, truncated, wrongly mapped or digest-mismatching block is invalidated
before that block contributes bytes. If discovered after response headers, the
server cannot substitute an HTTP error status. It invalidates the representation
and terminates the partial body rather than reporting a successful archive.

This does **not** prove that an unrequested part of a mutable source has remained
unchanged, nor that separate members were captured at one atomic instant.
Detecting arbitrary mutation elsewhere before a later offset requires a proven
reopenable storage generation or a complete reread. Changed/deleted old blocks
cannot be recovered without a retained copy, so they fail. Same size, reset mtime,
inode and device are diagnostics only, never integrity proof. The contract still
prevents a client from receiving requested source bytes different from the
captured logical version, without an archive cache.

The strong ETag names the captured deterministic ZIP representation and its
persisted block-digest manifest. It is not a claim that inode, mtime or a NAS
path are immutable. Expired, revoked, inaccessible, missing, malformed or
digest-mismatching data fails without path disclosure. Existing optional
generation handles may remain an optimization after their provider has been
independently proven, but they are not a prerequisite for the selected path.

The index belongs to its manifest and cascades away on expiry, revocation or
deletion. It has no independent game-data cache. Storage cost is one digest row
per `ceil(member_size / block_size)`, plus database row/index overhead. When no
valid index can be reused, construction adds one authorized complete source scan
before first attachment byte. That wait is part of click-to-first-byte and must
be reported separately from attachment-only latency.

The corrected execution contract makes both capture and archive admission
explicitly bounded. Capture is a complete forward pass per selected regular
file. It calculates each fixed-size SHA-256 block, member SHA-256 and ZIP CRC32
from the same bytes, validates identity before and after the pass, then commits
the layout and index atomically. Reuse is permitted only when the complete
format/revision, block algorithm and size, member identity, authorization and
source validation still match. Missing, incomplete or invalidated evidence
starts a new bounded preparation or fails controlled; it cannot be treated as a
current index.

Before headers, archive admission must validate the representation and mapping
revision, then visit members in persisted ordinal order. Each open, `fstat`,
authorization/structure check and close belongs to an off-loop worker. It keeps
only scalar results, never a list of descriptors, and releases the current
descriptor before opening the next member. The caller shields and awaits a
started worker on cancellation, so neither the descriptor nor its limiter slot
outlives the worker. Only completed admission may publish ETag, Content-Length,
Accept-Ranges, 200 or 206. The current synchronous preflight is not evidence of
this corrected contract and remains a Phase 56 implementation item.

The delivery worker uses a bounded worker-to-async queue so slow blocking NAS
reads and hashing do not block the event loop. Cancellation and abort release
the current descriptor, limiter slot and queued buffer. This is a plan contract,
not a claim that current runtime evidence has measured it.

## Evidence reset

All receipts written before the changes planned in 56-07 and 56-08 are historical
diagnostics only. They are not current success evidence for descriptor bounds,
nonblocking streaming, click-to-first-byte, cache inspection or the regular-file
integrity contract. Only a fresh 56-08 isolated measurement may populate those
rows.
