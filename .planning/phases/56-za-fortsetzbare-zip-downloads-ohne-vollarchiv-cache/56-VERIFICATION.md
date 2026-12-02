---
phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache
verified: 2026-12-02T22:29:05Z
status: gaps_found
score: 3/4 roadmap success criteria verified
re_verification:
  previous_status: technical_runtime_evidence_incomplete
  previous_score: not_scored
  gaps_closed:
    - "Archive preflight no longer keeps all selected member descriptors open and now runs off the request event loop before headers."
  gaps_remaining:
    - "Fresh verified-block runtime receipt for the isolated over-4-GiB fixture is absent."
    - "Manifest preparation has no implemented bounded, retryable preparation contract."
  regressions: []
gaps:
  - truth: "Isolated synthetic technical evidence covers the current verified-block implementation."
    status: failed
    reason: "Both current harness attempts stopped before application startup because disposable services were not ready. The post-change evidence file marks every protocol, integrity, resource, cache and extraction measurement NOT RUN."
    artifacts:
      - path: ".planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md"
        issue: "No successful current-code receipt exists."
    missing:
      - "One fresh isolated receipt for the current block-index implementation, including the required >4-GiB PS3 fixture, integrity, Range, failure, resource and cache observations."
  - truth: "Manifest preparation has a bounded, controlled preparation contract before a multi-gigabyte capture pass holds the create request open."
    status: failed
    reason: "create_manifest synchronously scans every selected member in its worker-thread call path. No byte/file deadline, persisted preparation state, progress result or controlled retryable timeout exists."
    artifacts:
      - path: "backend/handler/database/download_manifests_handler.py"
        issue: "The capture loop has no preparation budget or timeout outcome."
      - path: "backend/endpoints/download_manifests.py"
        issue: "The endpoint only offloads the unbounded operation with asyncio.to_thread."
    missing:
      - "An implemented bounded preparation policy, either a persisted pollable preparation lifecycle or explicit configured limits with a controlled retryable result, followed by fresh timing evidence."
  - truth: "Browser UAT material does not describe stale protocol observations as current verified-block evidence."
    status: partial
    reason: "56-UAT.md still says its pre-UAT record establishes 206 and If-Range observations, while the authoritative current evidence explicitly says application protocol behavior was NOT RUN."
    artifacts:
      - path: ".planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-UAT.md"
        issue: "Its introductory evidence statement conflicts with the fresh-only NOT RUN record."
    missing:
      - "Correct the UAT protocol to require fresh current-code HTTP evidence before browser execution, without carrying forward historical receipt success."
human_verification:
  - test: "Run Firefox and Chromium separately against a fresh isolated >4-GiB fixture after the technical receipt is available."
    expected: "Each browser's real download manager either resumes with the recorded ETag and a safe Range/If-Range response, or its limitation is recorded; extraction hashes and no-server-archive inspection are recorded."
    why_human: "Browser download-manager decisions and handheld behavior cannot be established from HTTP code inspection."
---

# Phase 56: Fortsetzbare ZIP-Downloads ohne Vollarchiv-Cache, Verification Report

**Phase Goal:** Extend the existing immutable manifest and standard browser ZIP delivery path with a deterministic, range-addressable ZIP/ZIP64 representation, so interrupted downloads can safely resume without materializing a whole archive or replaying its prefix. Preserve existing downloader selection and the inclusive large-game eligibility gate, and keep browser behavior claims limited to evidence actually obtained.

**Verified:** 2026-12-02T22:29:05Z
**Status:** gaps_found
**Re-verification:** Yes, after the block-index and preflight changes through `4d36b7612`.

## Goal Achievement

### Observable Truths

| # | Roadmap truth | Status | Codebase evidence |
| --- | --- | --- | --- |
| 1 | The standard attachment represents one selected logical manifest as deterministic, uncompressed ZIP/ZIP64 with strong validator and known length, without a stored ZIP or prefix replay. | VERIFIED | `DeterministicZipLayout` derives fixed records, offsets and length from persisted entries; `archive_etag` commits layout and index binding. `iter_archive_interval_segments` plans only the requested data intersection, and the attachment route uses it instead of `streaming_zip.py`. The representation is a verified logical version, not an asserted NAS snapshot. |
| 2 | An authenticated Range request handles Range and If-Range safely, returns controlled 200, 206, 412 and 416 outcomes, and does not join changed, expired, revoked, hidden or foreign bytes. | VERIFIED (static) | The protected endpoint gets a manifest for the requesting user, checks ROM visibility and lifecycle before `manifest_attachment_response`. The delivery module validates conditionals and one range. Each requested source block is opened, fully read, SHA-256 checked and closed in an off-loop worker before its slice can enter the response; mismatch invalidates the representation and aborts the body. |
| 3 | Enhanced folder delivery and the inclusive 4-GB shared-folder eligibility remain unchanged; unsupported browsers retain a normal ZIP attachment. | VERIFIED (static) | The attachment route remains the standard ZIP endpoint, `manifest_standard_delivery_source_kind` and existing folder route remain separate, and no change in this phase modifies the shared-download eligibility predicate. |
| 4 | Isolated evidence covers the current implementation with a non-zero >4-GiB nested PS3 fixture, resumes past 4 GiB, extraction, resources, changed/expired/concurrent outcomes and cache inspection. | FAILED | `56-PRE-UAT-EVIDENCE.md` records two cleaned-up harness attempts that failed before application startup. It marks all current-code runtime measurements NOT RUN. Historical receipts predate the block-index code and are expressly excluded. |

**Score:** 3/4 roadmap success criteria verified. The score does not turn the phase into a pass because criterion 4 is a required deliverable.

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `backend/utils/deterministic_zip64.py` | Deterministic ZIP64 layout and interval planner | VERIFIED | Substantive layout encoder, ZIP64 tail, strong ETag input and interval segmentation exist; no source-path or cache ownership is introduced. |
| `backend/models/download_manifest.py` and migration `0152_download_manifest_block_digests.py` | Persisted versioned, ordered SHA-256 block evidence | VERIFIED | Manifest-owned block digest rows are ordered, cascade-owned and format/index metadata is persisted. |
| `backend/handler/filesystem/download_manifest_transfer.py` | Verified bounded block reader | VERIFIED (static) | `_read_verified_archive_block` opens, reads the complete indexed block, checks SHA-256 and closes in `finally`; `iter_verified_chunks` exposes only a slice of that verified buffer through a one-slot async queue. |
| `backend/handler/download_manifest_delivery.py` | Existing attachment route wired to deterministic intervals | VERIFIED (static) | The persisted layout is selected before headers; source intervals call the archive lease. Preflight is now one shielded `asyncio.to_thread` worker, with each member descriptor closed before the next. |
| `backend/tools/measure_deterministic_zip64_delivery.py` and `56-PRE-UAT-EVIDENCE.md` | Fresh isolated technical evidence | FAILED | The tool exists, but the only current attempts stopped at disposable-service readiness. No current execution receipt exists. |
| `56-UAT.md` | Accurate browser handoff | PARTIAL | It correctly leaves browser observation pending, but wrongly describes stale pre-UAT HTTP observations as established. |

### Key Link Verification

| From | To | Via | Status | Details |
| --- | --- | --- | --- | --- |
| Protected attachment endpoint | Manifest delivery | authenticated user manifest, visibility and lifecycle checks, then `manifest_attachment_response` | WIRED | `backend/endpoints/download_manifests.py` performs the checks before forwarding Range headers. |
| Manifest delivery | Deterministic layout | `_persisted_archive_layout` and `iter_archive_interval_segments` | WIRED | Layout and persisted offsets are reconstructed and checked before `StreamingResponse`. |
| Delivery stream | Verified block reader | `open_verified_archive_manifest_member(...).lease.iter_verified_chunks(...)` | WIRED | The data path is async and does not call the legacy synchronous lease iterator. |
| Verified block reader | Persisted block digest | `_intersecting_archive_blocks` and `hashlib.sha256(verified)` | WIRED | Missing, malformed, overlapping or mismatching indexed blocks raise before their bytes are yielded. |
| Archive admission | Mapping authorization | `preflight_archive_manifest_members` inside shielded `asyncio.to_thread` | WIRED (static) | Each admission source is closed in its `finally`; no all-members-open list is retained. |

### Data-Flow Trace

The relevant data path is not a UI render flow. It is complete by inspection: persisted ordered archive entries and block-digest rows load with the owner-bound manifest, build a layout, plan a member-relative intersection, then pass that member and range to the mapping-bound worker. The worker returns a newly verified bytes buffer, not a path or a later source read, to the async response iterator.

### Behavioral Spot-Checks

No runtime spot-check was run by this verifier. The task rules prohibit new tests and browser automation before live UAT, and the only permitted isolated current-code harness has no successful application run. Static inspection is not substituted for runtime success.

### Review Follow-up

The interim review's descriptor-leak and event-loop findings are statically addressed by `4d36b7612`: admission is sequential, descriptors close per member, and the blocking admission call is shielded in a worker before headers. The remaining WR-01 finding is still real: manifest creation scans all selected members without a configured bound, lifecycle state or retryable timeout. Documentation alone does not close that product gap.

### Requirements Coverage

`D-01` through `D-12` are phase-local delivery requirements, not separately described in `REQUIREMENTS.md`. Their relevant implementation areas are covered by the static artifacts above. Runtime-dependent evidence, especially the current large-fixture measurements and browser boundary, remains blocked by the first gap. No later roadmap phase specifically owns this work, so it is not deferred.

### Anti-Patterns Found

No `TODO`, `FIXME` or `XXX` debt marker was found in the principal changed production files. The decisive issues are missing runtime evidence, an unimplemented bounded preparation contract, and stale evidence wording, not a placeholder implementation.

### Human Verification Required

After the fresh isolated receipt exists, execute the separate Firefox and Chromium UAT protocol in `56-UAT.md`. Confirm ordinary attachment interruption and resume, record actual request/response headers, test changed or expired sources, inspect that no archive was materialized server-side, and extract/compare hashes. Handheld behavior remains a separate real-device observation.

## Gaps Summary

The static delivery architecture is substantially implemented: deterministic ZIP64 layout, persisted block index, range wiring, block-before-output verification, sequential descriptor-safe admission, and off-loop source work are all present and connected. It is nevertheless not phase-complete. The required fresh current-code runtime receipt does not exist, preparation can still hold a manifest-create request for an unbounded full source scan, and the browser handoff references protocol observations that the authoritative current evidence says were not run. These must be corrected before Phase 56 can be presented for live UAT as technically ready.

---

_Verified: 2026-12-02T22:29:05Z_
_Verifier: gsd-verifier_
