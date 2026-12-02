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

At manifest capture, the existing mandatory whole-member read also calculates
fixed-size SHA-256 chunk digests, CRC32 and member SHA-256 in one pass. The
database persists the archive representation revision, chunk size, ordinal chunk
digests and member association. A resumed range resolves only intersecting chunks.
It reads a complete requested chunk into a bounded buffer, compares its digest,
then emits only the requested slice. A descriptor is opened, verified and closed
for one chunk at a time. Thus a changed or missing requested chunk produces a
controlled failure before any bytes from that chunk can join the archive.

This does **not** prove that an unrequested part of a mutable source has remained
unchanged. Detecting an arbitrary mutation elsewhere before a later offset would
require either a reopenable storage generation or a complete reread. The contract
must state this boundary plainly. It still prevents a client from receiving bytes
that differ from the captured ZIP representation, which is the safety property
needed to avoid a corrupt mixed archive without an archive cache.

The strong ETag names the captured deterministic ZIP representation and its
persisted chunk-digest manifest. It is not a claim that inode, mtime or a NAS
path are immutable. Expired, revoked, inaccessible, missing, malformed or
digest-mismatching data fails without path disclosure. Existing optional
generation handles may remain an optimization after their provider has been
independently proven, but they are not a prerequisite for the selected path.

## Evidence reset

All receipts written before the changes planned in 56-07 and 56-08 are historical
diagnostics only. They are not current success evidence for descriptor bounds,
nonblocking streaming, click-to-first-byte, cache inspection or the regular-file
integrity contract. Only a fresh 56-08 isolated measurement may populate those
rows.
