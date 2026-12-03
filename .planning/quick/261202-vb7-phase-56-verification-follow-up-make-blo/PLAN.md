---
type: quick
id: 261202-vb7
slug: phase-56-verification-follow-up-make-blo
status: planned
scope: phase-56-wr-01-synchronous-preparation-contract-and-evidence-correction
product_code_changes: false
files_modified:
  - docs/BACKEND_ARCHITECTURE.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-UAT.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-VERIFICATION.md
  - .planning/quick/261202-vb7-phase-56-verification-follow-up-make-blo/SUMMARY.md
must_haves:
  truths:
    - "The initial manifest capture remains one synchronous, authorized source pass in the existing manifest request path. It is not represented as a queued job, alternate downloader, endpoint, browser polling contract or server-side ZIP cache."
    - "The delivery review findings are described accurately: archive admission is sequential and descriptor-bounded, and blocking admission and verified block I/O run off the request event loop with existing cancellation cleanup boundaries."
    - "Click-to-first-byte includes the complete initial manifest capture. A slow but advancing local or NAS source has no invented whole-capture deadline, while capture and source failures remain controlled rejections rather than partial ready archives."
    - "UAT material does not present historical HTTP range observations as evidence for the current verified-block implementation; only a fresh isolated current-code receipt may do so."
  artifacts:
    - path: docs/BACKEND_ARCHITECTURE.md
      provides: "Accurate synchronous preparation, integrity and cancellation contract"
    - path: .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-UAT.md
      provides: "Fresh-evidence-only browser handoff"
    - path: .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md
      provides: "Current measurement status without stale success claims"
  key_links:
    - from: backend/endpoints/download_manifests.py
      to: backend/handler/database/download_manifests_handler.py
      via: "existing asyncio.to_thread synchronous create_manifest call"
      pattern: "asyncio.to_thread.*create_manifest"
    - from: backend/handler/download_manifest_delivery.py
      to: backend/handler/database/download_manifest_preflight.py
      via: "sequential off-loop archive admission before response headers"
      pattern: "asyncio.to_thread.*preflight_archive_manifest_members"
---

# Quick Plan: Correct the synchronous preparation contract and its evidence

## Boundary

This Quick replaces the superseded proposal for durable RQ preparation,
`202` polling, retry/cancel endpoints and frontend polling. The human explicitly
accepted the existing full initial capture. Therefore the manifest creation path
remains synchronous: the authorized request performs one complete capture pass
before it receives a ready manifest or a controlled failure. No job state,
database migration, new endpoint, frontend behavior, second downloader, ZIP
cache, archive copy or NAS snapshot premise may be added here.

The first two interim-review issues have already been corrected in the existing
delivery path: `preflight_archive_manifest_members` opens and closes one member
at a time, and `_preflight_archive_sources` runs it in a shielded worker before
headers. The verified-block lease already performs blocking read/hash work in
its worker bridge and has explicit cancellation cleanup. This Quick must not
reimplement either mechanism. It records their actual limits, including that a
currently blocking kernel/NAS read cannot be forcibly stopped before it returns.

No pytest, Vitest, browser automation or full suite is added or run before live
UAT. The existing isolated manual measurement tool may be run unchanged. A
failed disposable environment produces a sanitized `NOT RUN` receipt, never a
synthetic success claim.

## Tasks

1. **Confirm the smallest correct product scope and retain the synchronous path**

   Inspect the current implementation at the two interim-review boundaries and
   record the decision in the Quick summary: `create_download_manifest` invokes
   the existing `create_manifest` synchronously through `asyncio.to_thread`,
   capture computes member SHA-256, CRC32 and block hashes in the same source
   pass, and it only returns a valid manifest after that work completes. Confirm
   by code inspection that range admission opens/closes each source before the
   next and that the response path does not invoke blocking source I/O on the
   event loop. Do not modify production code in this Quick: the reviewed
   descriptor/event-loop fixes already exist, and an RQ lifecycle would broaden
   the contract beyond the accepted approach.

   State exact failure and cancellation boundaries, not assumptions. A capture
   read/mapping/hash mismatch must reach the existing controlled manifest-create
   rejection and must not expose a partial ready archive. A client disconnect or
   task cancellation cannot promise to interrupt a currently blocking source
   read, so it must not be documented as immediate cancellation or as durable
   background work. Preserve the existing descriptor/context-manager ownership;
   do not add a deadline that rejects a steadily advancing source.

2. **Publish accurate preparation and browser-evidence documentation**

   Update `docs/BACKEND_ARCHITECTURE.md` and the Phase 56 verification material
   to describe one authorized full capture pass as part of click-to-first-byte,
   distinct from post-ready attachment latency. It must say that valid persisted
   capture evidence may be reused only under its existing identity checks, that
   missing or changed source bytes fail safely, and that the hash index is not
   an atomic mutable-storage snapshot or a copy from which vanished bytes can be
   recovered. Explain bounded descriptor ownership, off-event-loop blocking I/O
   and the cooperative cancellation boundary without claiming instant abort.

   Remove the stale claim in `56-UAT.md` that a prior receipt establishes 206,
   `If-Range` or resume facts. Require a fresh current-code isolated HTTP receipt
   before either browser protocol begins. Align `56-PRE-UAT-EVIDENCE.md` and
   `56-VERIFICATION.md`: historical receipts stay historical, and any current
   run must report preparation-plus-first-byte time, not attachment-only TTFB.
   Keep Firefox, Chromium and handheld behavior explicitly pending human UAT.

3. **Replace the obsolete receipt only with a fresh isolated measurement**

   Run the existing `backend/tools/measure_deterministic_zip64_delivery.py`
   unchanged against an isolated, job-owned `$TMPDIR` fixture if its disposable
   prerequisites become ready. It must measure a non-zero PS3 hierarchy with a
   member over 4 GiB, capture-start through first attachment byte, manifest
   capture timing/index footprint, admission descriptor maximum for a
   realistically many-member case, off-loop responsiveness during slow source
   I/O, block-before-output behavior, source mutation/EOF rejection, and
   cleanup. It must not use production/NAS data or retain a ZIP archive.

   Replace, do not append to, older success wording only when that run actually
   finishes. Retain sanitized measured facts only. If the isolated services or
   fixture cannot run, record `NOT RUN`, the concrete non-secret reason and
   cleanup result. Do not reinterpret a harness or HTTP observation as Firefox,
   Chromium or handheld UAT.

## Verification

- Inspect the named implementation paths and use targeted `uv run python -m
  compileall` plus `trunk check` only for documentation/runtime files actually
  touched. Do not run a test suite, pytest, Vitest or browser automation.
- Run `git diff --check` and inspect `git status --short` before committing.
- Confirm documentation contains no `202`, RQ worker, polling endpoint,
  preparation retry API or stale established-HTTP claim for this flow.
- The optional manual receipt is evidence only when it is a fresh successful
  current-code run; otherwise leave its result `NOT RUN`.

## Acceptance Criteria

- The Quick does not expand the existing synchronous manifest path into a
  second workflow and makes no production-code change unless a newly discovered
  direct correctness defect makes the already-reviewed resource guarantees
  false.
- Documentation measures and describes the full preparation-plus-first-byte
  wait honestly, without a fabricated duration cutoff or snapshot guarantee.
- The browser handoff contains no historical HTTP success as proof and clearly
  separates protocol evidence from pending Firefox/Chromium/handheld UAT.
