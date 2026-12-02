---
phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache
plan: "08"
subsystem: downloads
tags: [zip64, range, block-hash, async-io]
requires:
  - plan: 56-07
    provides: persisted 4 MiB SHA-256 block index and deterministic ZIP64 facts
provides:
  - verified-block source delivery for the existing ZIP attachment path
  - bounded off-loop producer cleanup and descriptor ownership
  - current isolated technical receipt for the implemented contract
affects: [manifest-delivery, deterministic-zip64, pre-uat-evidence]
tech-stack:
  added: []
  patterns: [verified-buffer-before-output, bounded-async-producer]
key-files:
  created: []
  modified:
    - backend/handler/filesystem/download_manifest_transfer.py
    - backend/handler/download_manifest_delivery.py
    - backend/tools/measure_deterministic_zip64_delivery.py
    - docs/BACKEND_ARCHITECTURE.md
    - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md
    - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-VERIFICATION.md
decisions:
  - "A block is read, SHA-256 checked and buffered before any requested source byte is emitted."
  - "A verified block is a logical download version, not an atomic storage snapshot."
  - "Client cancellation releases worker ownership without revoking an otherwise valid ETag representation."
verification:
  - "Targeted Trunk and compile checks were recorded by the executing quick fixes."
  - "A fresh isolated >4-GiB receipt is recorded in 56-PRE-UAT-EVIDENCE.md."
  - "Firefox, Chromium and handheld download-manager behavior remains external human UAT."
completed: 2026-12-02
---

# Phase 56 Plan 08: Verified-block ZIP delivery summary

## Delivered

- The existing deterministic ZIP64 attachment path reads each requested source
  interval through its persisted block index. A worker opens one source block,
  reads it into the bounded block buffer, verifies its SHA-256 digest, and only
  then yields the requested slice from that exact buffer.
- Blocking read, seek, stat and hashing work is owned by a bounded off-loop
  producer. Descriptor, limiter and queued-buffer cleanup are handled on normal
  completion, source failure and cancellation.
- Archive admission validates selected members sequentially without retaining a
  descriptor per member. The later CR-01 correction moved that blocking
  preflight into the off-loop worker before response headers.
- Regular client abort no longer invalidates a valid archive representation, so
  a matching `If-Range` can resume against its original strong ETag. Source,
  hash and lifecycle failures remain fail-closed.

## Evidence

The fresh current-code isolated receipt is recorded in
`56-PRE-UAT-EVIDENCE.md`. It covers a 50-member PS3 fixture with a
4,378,853,376-byte member, ZIP extraction hash equality, the implemented
200/206/412/416 and If-Range matrix, a resume interval above 4 GiB that reads
only its 4 MiB verified block, source-change rejection with no mixed bytes,
expiry, four concurrent ranges, bounded FD/RSS observations, no retained ZIP
cache and cleanup of the disposable resources.

The receipt does not claim unmeasured restart, rights-revocation,
missing/truncated-source, equal-size/reset-mtime or every mutation timing case.
It also does not substitute for browser download-manager UAT.

## Execution record

- Initial plan implementation: `303843ab5`.
- Fresh-evidence status was initially recorded as not run: `c186a008f`.
- Preflight, preparation, harness and If-Range follow-up corrections were
  completed through GSD quick tasks, culminating in `f3d803d21` and
  `faa7d72cc`.

## Verification

Targeted compile and Trunk checks were executed for the touched implementation
and harness paths. No pytest, Vitest, browser automation or test suite was
started before live UAT. The phase verification records the technical criteria
as evidenced and retains external Firefox, Chromium and handheld UAT as open.
