---
phase: 56
status: technical_runtime_evidence_incomplete
verified: 2026-12-02
scope: block-index verified ZIP delivery, browser acceptance pending
---

# Phase 56 Verification

## Current implementation findings

The standard existing ZIP attachment path now creates deterministic ZIP64
records from the persisted layout and delegates source-data intervals to a
block-index reader. The reader calculates intersecting member blocks, opens one
mapping-authorized descriptor per block in a worker thread, reads the complete
block, checks its persisted SHA-256 and closes the descriptor before returning
only the requested slice through a one-slot async queue. It never uses the
source again after verification for output.

This is a logical verified download version. It is not a claim that regular
local or NAS files form an atomic snapshot: an unrequested mutation is not
detected, and an old changed/deleted block cannot be recovered without a copy.
A requested changed, missing or truncated block fails before bytes from that
block cross the response boundary. A failure found after headers invalidates
the representation and ends the partial response rather than reporting a false
successful archive.

## Verified static checks

- `compileall` passed for the changed delivery, filesystem and harness modules.
- Scoped `trunk check` passed for those modules and the backend architecture
  documentation.
- No pytest, Vitest, browser automation or whole test suite was added or run.

## Runtime evidence gap

The fresh isolated >4 GiB synthetic PS3 harness created its fixture but both
attempts failed before application startup because disposable services did not
become ready. Each run removed its fixture root and Compose volumes. Therefore
the current code has **no successful runtime receipt** for protocol status,
integrity extraction, range trace, resource metrics, lifecycle handling or
cache inspection. `56-PRE-UAT-EVIDENCE.md` is the authority for this explicit
`NOT RUN` state; earlier receipts are not evidence for the corrected code.

## Pending evidence

- Isolated current-code measurement for block-buffer integrity, offsets beyond
  4 GiB, ZIP boundaries, expiry/revocation, service restart, errors, cancellation,
  concurrent streams, disk/RSS/FD/index metrics and cache inspection.
- Current-code measurement for thousands of archive members, descriptor peak,
  cancellation ownership during off-loop admission, a slow-source concurrent
  request, full preparation click-to-first-byte and configured bounded
  preparation/retry behavior. These are required for CR-01 and WR-01 and are
  **NOT RUN** until a redacted isolated receipt records them.
- Human Firefox, Chromium and handheld UAT, kept separate from HTTP protocol
  evidence. Standard ZIP extraction stays manual; folder output is limited to
  the existing supported enhanced downloader.
