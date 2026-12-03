---
type: quick
id: 261202-uxo
slug: phase56-preflight-and-preparation-contract
status: completed
scope: phase-56-cr-01-wr-01-planning-correction
product_code_changes: true
files_modified:
  - backend/handler/download_manifest_delivery.py
  - docs/BACKEND_ARCHITECTURE.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-08-PLAN.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-CONTINUATION-DECISION.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-FEASIBILITY.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-REVIEW.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md
  - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-VERIFICATION.md
must_haves:
  truths:
    - "Archive admission can be implemented without retaining a descriptor per selected PS3 member, and any blocking mapping preflight is complete before response headers are published."
    - "A cancelled archive preflight has one explicit owner for every worker, descriptor and limiter slot, and cannot leave a worker running after the request has released its resources."
    - "The planned persisted SHA-256 block index is explicitly a bounded, capture-time preparation pass, and click-to-first-byte includes that preparation rather than reporting only post-manifest GET latency."
    - "No current receipt is described as proof for the corrected architecture; fresh technical evidence remains an open Phase 56 requirement."
  artifacts:
    - path: .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-08-PLAN.md
      provides: "Executable CR-01 and WR-01 implementation contract"
    - path: .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-FEASIBILITY.md
      provides: "Transparent preparation, waiting-time and index-lifecycle analysis"
    - path: .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-VERIFICATION.md
      provides: "Fresh-evidence-only verification status"
  key_links:
    - from: backend/handler/download_manifest_delivery.py
      to: backend/handler/database/download_manifest_preflight.py
      via: "off-loop, sequential admission before StreamingResponse construction"
      pattern: "to_thread|preflight_archive_manifest_members"
    - from: backend/handler/database/download_manifests_handler.py
      to: backend/handler/filesystem/download_manifest_transfer.py
      via: "capture-time complete-file pass persists ordered SHA-256 blocks, CRC32 and member SHA-256"
      pattern: "capture_download_manifest_member|block_digests"
---

# Quick Plan: Correct the Phase 56 Preflight and Preparation Contract

## Boundary

This Quick is a planning correction for review findings CR-01 and WR-01 only.
It changes no product source, schema, migration, test, browser harness, runtime
resource, measurement receipt, production/NAS file, proxy configuration or
frontend behavior. Its output is an executable correction to the remaining
Phase 56 plan and factual planning records. The existing standard ZIP route and
the existing enhanced folder downloader remain the only downloader paths.

The current implementation must not be represented as having passed this
corrected contract. Earlier receipts concern earlier product states and remain
historical observations only. A fresh isolated protocol measurement after the
product changes is still required by Phase 56 and is explicitly outside this
Quick.

## Tasks

1. **Specify bounded, off-loop archive admission before headers**

   Update `56-08-PLAN.md`, `56-CONTINUATION-DECISION.md`, and `56-REVIEW.md`
   with the concrete CR-01 execution contract, based on the existing
   `ManifestZipPreflight.preflight_archive_manifest_members`,
   `MappingReadContext`, `ConcurrencyLimiter`, and the archive transfer worker
   pattern in `download_manifest_transfer.py`.

   - Require archive admission to validate the manifest contract and mapping
     revision first, then visit selected members in persisted archive ordinal
     order. For each member, open through the existing mapping-bound download
     capability, validate authorization, normalized destination and structural
     identity, then close that descriptor before examining the next member.
     It may retain only scalar validation facts, never a list of live access
     objects. Peak descriptors must therefore be bounded by the configured
     per-request/preflight limit rather than member count, including a fixture
     with thousands of files.
   - Require all filesystem mapping opens, `fstat`, and source checks for this
     preflight to run off the request event loop through the project’s existing
     thread-worker pattern. The async delivery adapter must await the complete
     preflight before creating `StreamingResponse` or emitting `ETag`,
     `Content-Length`, `Accept-Ranges`, `200`, or `206` headers. A controlled
     authorization, mapping, missing-source or structural mismatch before that
     point maps through the existing opaque error path, normally `412` for a
     stale archive representation and the established mapped-read result where
     applicable. It must not downgrade to the legacy forward stream after a
     deterministic representation has been selected.
   - Define cancellation ownership precisely: a preflight worker owns a
     currently opened descriptor and closes it in its own `finally`; an async
     caller shields and awaits a started thread task before propagating
     cancellation, so it neither leaks an FD nor releases a limiter slot while
     the blocking worker still runs. The limiter wraps the actual blocking
     work, is released exactly once, and cancellation before headers publishes
     no response body. Archive block workers retain the same ownership and
     backpressure rule, opening at most the bounded work required for one
     verified block.
   - Preserve the successful-header path exactly: only completed admission
     proceeds to the existing deterministic ZIP layout and verified-block
     stream; the stream still checks a complete SHA-256 block before emitting
     any bytes from it. Do not introduce a second downloader, a whole ZIP
     cache, a prefix replay, broad pre-opened source collection or a claim that
     inode/mtime proves immutable content.

2. **Make block-index preparation and click-to-first-byte evidence honest**

   Update `56-FEASIBILITY.md`, `56-PRE-UAT-EVIDENCE.md`, and
   `56-VERIFICATION.md` with the WR-01 preparation contract and the exact
   remaining evidence conditions.

   - State that a resumable manifest has a bounded, persisted block index:
     one capture-time forward pass per selected regular source reads fixed-size
     blocks, calculates standard SHA-256 for every block and the member SHA-256
     plus ZIP CRC32 from those same bytes, verifies the capture identity before
     and after the pass, and persists the member evidence, deterministic layout
     and index atomically. No additional source copy or ZIP is written. An
     already persisted index is reusable only when its complete format/revision,
     block algorithm/size, selected member identity, authorization and source
     validation still match. Missing, incomplete or invalidated evidence starts
     a new bounded preparation or fails controlled, never silently reuses
     stale facts.
   - State the unavoidable limit accurately: this gives a verified logical
     download version, not an atomic NAS snapshot. Mutation between files or
     blocks can make capture fail; a later missing or mismatching old block
     cannot be recovered without a copy and therefore invalidates the manifest
     and terminates delivery before that block’s bytes. Same-size and reset
     mtime replacement is detected at later delivery by the persisted block
     SHA-256 comparison, not asserted safe from metadata alone.
   - Define the reported click-to-first-byte interval as user action to first
     HTTP response bytes, including authorization, selection, complete manifest
     preparation, all capture passes, database persistence and archive
     admission. A separate post-manifest attachment response latency may be
     recorded, but must never be labelled click-to-first-byte. The fresh Phase
     56 run must measure both on the >4 GiB fixture and, where feasible, a
     controlled NAS-like latency setup, together with preparation duration,
     index/DB byte growth, block size, limiter capacity, peak descriptor/RSS
     bounds and cleanup lifecycle. It must not extrapolate an old receipt.
   - Mark every CR-01/WR-01 measurement, including high-member-count FD peak,
     slow-source responsiveness, cancellation cleanup, full-preparation
     click-to-first-byte, 21 GiB scalability, index retention/cleanup and
     fresh post-change integrity measurement as **NOT RUN** until it has a
     current redacted isolated receipt. Keep Firefox, Chromium and handheld
     resume as separate human UAT, not an implication of HTTP range behavior.

## Verification

- Validate this Quick plan with `gsd-sdk query frontmatter.validate
  .planning/quick/261202-uxo-phase56-preflight-and-preparation-contract/PLAN.md
  --schema quick` when available, and inspect the plan manually if the local
  quick schema does not expose a validator.
- Review the corrected Phase 56 planning text against
  `backend/handler/download_manifest_delivery.py`,
  `backend/handler/database/download_manifest_preflight.py`,
  `backend/handler/filesystem/download_manifest_transfer.py`, and
  `backend/handler/database/download_manifests_handler.py` without changing
  them. Confirm that the plan names the existing integration boundaries and
  does not invent an immutable storage-generation capability.
- Run `git diff --check` and inspect `git status --short`. The Quick changes
  only planning/evidence documents. Do not create or run tests, test suites,
  browser automation, runtime measurements, temporary Docker resources, or
  product code in this Quick.

## Acceptance Criteria

- The remaining Phase 56 plan has a deterministic off-loop, sequential,
  descriptor-bounded preflight contract with cancellation-safe ownership and
  before-header error behavior.
- Preparation cost, limitations and logical-version semantics of the persisted
  block index are explicit, including accurate click-to-first-byte boundaries.
- Earlier receipts are never presented as current success evidence for the
  corrected architecture, and all fresh-evidence obligations remain visibly
  open.
