# Phase 56 Plan Check: 56-07 and 56-08

**Checked:** 2026-12-02
**Plans:** `56-07-PLAN.md`, `56-08-PLAN.md`
**Result:** PASS after one plan correction

## Goal-backward coverage

| Required truth | Planned coverage |
| --- | --- |
| Manifest-bound, ordered SHA-256 block index, CRC32, ZIP facts, restart-safe representation and ETag | 56-07 task 1 |
| No immutable-storage claim from inode, mtime, size or path | 56-07 tasks 1 and 3, continuation decision |
| No all-members-open preflight and no FD accumulation | 56-07 task 2 |
| Deterministic ZIP64 plus Range, If-Range, If-Match and 200/206/412/416 | 56-08 task 1 |
| Verify complete source block before emitting a slice from that same buffer | 56-08 task 1 |
| Blocking reads and hashing outside the event loop with cancellation-safe ownership | 56-08 task 2 |
| Fresh post-change isolated PS3 evidence, including capture-inclusive first byte, resources, offsets and failures | 56-08 task 3 |
| Existing browser paths and 4 GB gate retained, browser proof remains human UAT | 56-08 context and tasks 1 and 3 |

## Correction applied

The original wording implied that a same-size, reset-mtime mutation during one
capture pass must be detected from a final source hash. That is not provable
without an additional complete read or a storage generation capability, both of
which are outside the chosen contract. The plans now require truthful logical
version semantics: reject a capture-time change when existing authoritative
evidence exposes it, otherwise record only the observed block sequence and
never call it an atomic storage snapshot. The fresh receipt must distinguish
this boundary from the later per-block mismatch failure and from a mutation
after a block has already been verified into its output buffer.

## Plan quality checks

- Both plans have three complete autonomous tasks with files, actions,
  verification and measurable completion criteria.
- Dependencies are linear and valid: 56-07 depends on completed 56-06; 56-08
  depends on 56-07. Waves 7 and 8 are consistent.
- The plans contain no new test suite, browser automation, second downloader,
  whole ZIP cache, NAS snapshot assumption, release or main-merge work.
- All D-01 through D-12 are covered across the two plan frontmatters and their
  explicit preservation clauses. The broader phase requirements remain owned
  by completed plans 56-01 through 56-06.

## Execution guard

Only an actual post-change isolated receipt may claim runtime facts. If the
fixture, storage, migration or measurement prerequisite cannot be completed,
the receipt must say `NOT RUN`, clean up, and not revive older receipts.
