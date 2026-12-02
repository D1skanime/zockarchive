---
phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache
verified: 2026-12-02T23:43:00Z
status: gaps_found
score: 4/4 roadmap success criteria verified
re_verification:
  previous_status: technical_runtime_evidence_incomplete
  previous_score: not_scored
  gaps_closed:
    - "Archive preflight no longer keeps all selected member descriptors open and now runs off the request event loop before headers."
    - "Fresh current-code isolated verified-block runtime receipt covers the over-4-GiB fixture, extraction, response matrix, cache, resources and source mutation."
  gaps_remaining:
    - "External Firefox, Chromium and handheld UAT remains pending; HTTP evidence is not browser-resume proof."
  regressions: []
gaps:
  - truth: "Isolated synthetic technical evidence covers the current verified-block implementation."
    status: verified
    reason: "A fresh session-based receipt completed the current block-index implementation with the disposable 4,378,853,376-byte PS3 fixture, extraction/hash equality, HTTP matrix, >4-GiB raw-block trace, mutation rejection, expiry, concurrency, resources and cache cleanup."
    artifacts:
      - path: ".planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md"
        issue: "Records the fresh current-code receipt and its explicitly unmeasured boundaries."
human_verification:
  - test: "Run Firefox and Chromium separately against a fresh isolated >4-GiB fixture after the technical receipt is available."
    expected: "Each browser's real download manager either resumes with the recorded ETag and a safe Range/If-Range response, or its limitation is recorded; extraction hashes and no-server-archive inspection are recorded."
    why_human: "Browser download-manager decisions and handheld behavior cannot be established from HTTP code inspection."
---

# Phase 56: Fortsetzbare ZIP-Downloads ohne Vollarchiv-Cache, Verification Report

**Phase Goal:** Extend the existing immutable manifest and standard browser ZIP delivery path with a deterministic, range-addressable ZIP/ZIP64 representation, so interrupted downloads can safely resume without materializing a whole archive or replaying its prefix. Preserve existing downloader selection and the inclusive large-game eligibility gate, and keep browser behavior claims limited to evidence actually obtained.

**Verified:** 2026-12-02T23:43:00Z
**Status:** gaps_found
**Re-verification:** Yes, after the block-index and preflight changes through `4d36b7612`.

## Goal Achievement

### Observable Truths

| # | Roadmap truth | Status | Codebase evidence |
| --- | --- | --- | --- |
| 1 | The standard attachment represents one selected logical manifest as deterministic, uncompressed ZIP/ZIP64 with strong validator and known length, without a stored ZIP or prefix replay. | VERIFIED | `DeterministicZipLayout` derives fixed records, offsets and length from persisted entries; `archive_etag` commits layout and index binding. `iter_archive_interval_segments` plans only the requested data intersection, and the attachment route uses it instead of `streaming_zip.py`. The representation is a verified logical version, not an asserted NAS snapshot. |
| 2 | An authenticated Range request handles Range and If-Range safely, returns controlled 200, 206, 412 and 416 outcomes, and does not join changed, expired, revoked, hidden or foreign bytes. | VERIFIED (static) | The protected endpoint gets a manifest for the requesting user, checks ROM visibility and lifecycle before `manifest_attachment_response`. The delivery module validates conditionals and one range. Each requested source block is opened, fully read, SHA-256 checked and closed in an off-loop worker before its slice can enter the response; mismatch invalidates the representation and aborts the body. |
| 3 | Enhanced folder delivery and the inclusive 4-GB shared-folder eligibility remain unchanged; unsupported browsers retain a normal ZIP attachment. | VERIFIED (static) | The attachment route remains the standard ZIP endpoint, `manifest_standard_delivery_source_kind` and existing folder route remain separate, and no change in this phase modifies the shared-download eligibility predicate. |
| 4 | Isolated evidence covers the current implementation with a non-zero >4-GiB nested PS3 fixture, resumes past 4 GiB, extraction, resources, changed/expired/concurrent outcomes and cache inspection. | VERIFIED | Fresh session-run: 50-member, 4,378,853,376-byte fixture; source/extracted SHA-256 inventory equality; 200/206/412/416 matrix; matching If-Range 206; >4-GiB block trace without prefix replay; controlled 409 mutation, 410 expiry, four 206 concurrent requests, bounded FD/RSS, empty cache roots and cleanup. |

**Score:** 4/4 roadmap success criteria verified. Browser and handheld behavior remains a separate pending human-UAT boundary, not an inferred completion claim.

### Required Artifacts

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `backend/utils/deterministic_zip64.py` | Deterministic ZIP64 layout and interval planner | VERIFIED | Substantive layout encoder, ZIP64 tail, strong ETag input and interval segmentation exist; no source-path or cache ownership is introduced. |
| `backend/models/download_manifest.py` and migration `0152_download_manifest_block_digests.py` | Persisted versioned, ordered SHA-256 block evidence | VERIFIED | Manifest-owned block digest rows are ordered, cascade-owned and format/index metadata is persisted. |
| `backend/handler/filesystem/download_manifest_transfer.py` | Verified bounded block reader | VERIFIED (static) | `_read_verified_archive_block` opens, reads the complete indexed block, checks SHA-256 and closes in `finally`; `iter_verified_chunks` exposes only a slice of that verified buffer through a one-slot async queue. |
| `backend/handler/download_manifest_delivery.py` | Existing attachment route wired to deterministic intervals | VERIFIED (static) | The persisted layout is selected before headers; source intervals call the archive lease. Preflight is now one shielded `asyncio.to_thread` worker, with each member descriptor closed before the next. |
| `backend/tools/measure_deterministic_zip64_delivery.py` and `56-PRE-UAT-EVIDENCE.md` | Fresh isolated technical evidence | VERIFIED | Fresh session-run succeeded with the current code. It records fixture/ZIP sizes, source/extracted SHA equality, HTTP matrix, >4-GiB trace, mutation/expiry/concurrency, resource/cache observations and cleanup. |
| `56-UAT.md` | Accurate browser handoff | VERIFIED | It requires fresh current-code HTTP evidence before browser work, preserves the pending browser boundary, and makes no historical protocol-success claim. |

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

The fresh manual isolated harness is current runtime evidence, not a test suite:
it completed the range/conditional matrix, ZIP extraction/hash comparison,
over-4-GiB direct block trace, changed-source rejection, expiry and bounded
concurrency. Its timings are local-isolate observations only; browser behavior
and unmeasured mutation/restart cases are not inferred.

### Review Follow-up

The interim review's descriptor-leak and event-loop findings are statically addressed by `4d36b7612`: admission is sequential, descriptors close per member, and the blocking admission call is shielded in a worker before headers. The selected contract keeps one complete authorized capture pass synchronous. It does not invent a whole-capture deadline for a steadily advancing local or NAS source, nor does it claim that cancellation can interrupt a kernel or NAS read already in progress. Capture failures remain controlled rejections and must be measured with the fresh receipt.

### Requirements Coverage

`D-01` through `D-12` are phase-local delivery requirements, not separately described in `REQUIREMENTS.md`. Fresh runtime evidence now covers the large fixture and protocol/resource contract. Firefox, Chromium and handheld behavior remains owned by the human-UAT protocol; no later roadmap phase is substituted for it.

### Anti-Patterns Found

No `TODO`, `FIXME` or `XXX` debt marker was found in the principal changed production files. The decisive issue is missing current-code runtime evidence, not a placeholder implementation. The synchronous capture contract and the stale-evidence wording are now documented accurately.

### Human Verification Required

Execute the separate Firefox and Chromium UAT protocol in `56-UAT.md` against
the isolated fixture. Confirm ordinary attachment interruption and resume,
record actual request/response headers, test changed or expired sources,
inspect that no archive was materialized server-side, and extract/compare
hashes. Handheld behavior remains a separate real-device observation.

## Gaps Summary

The deterministic ZIP64 layout, persisted block index, range wiring,
block-before-output verification, sequential descriptor-safe admission and
off-loop source work are implemented and now have a fresh isolated technical
receipt. The remaining gap is strictly external browser/handheld UAT. It must
not be filled by treating HTTP `206` as download-manager evidence.

---

_Verified: 2026-12-02T23:43:00Z_
_Verifier: gsd-verifier_
