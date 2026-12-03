---
id: 261202-l7r
status: completed_with_limitation
---

# Quick 261202-l7r Summary

## Outcome

The deterministic ZIP Range representation now requires an opaque,
storage-issued immutable generation binding. The current mapped filesystem
cannot reopen such a generation, so new manifests deliberately retain the
existing forward-only ZIP route rather than issuing a resumable ETag from
size, mtime, inode or a capture hash. Direct-member early EOF now raises the
typed source-change failure, invalidates the manifest lifecycle, and cannot
mark an attributed transfer served.

## Verification

- Python compilation and targeted Trunk checks passed for the changed files.
- The isolated measurement fixture was created with its non-zero >4 GiB member,
  but its disposable services did not become ready. The root and Compose
  volumes were removed. No runtime receipt, browser proof, proxy claim or
  resume-success claim was published.

## Known limitation

No configured storage provider currently exposes a capture-and-reopen immutable
generation capability. Implementing that provider contract is required before
the deterministic ZIP Range path can be enabled and measured.
