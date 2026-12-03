---
phase: 56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache
plan: 261202-kj6
subsystem: verification
tags: [zip64, range, if-range, d11, evidence]
requires:
  - phase: 56
    provides: deterministic ZIP64 delivery and isolated measurement harness
provides:
  - Accurate D-11 resume, active-resource, and cache-inventory receipt
affects: [phase-56-uat]
tech-stack:
  added: []
  patterns: [redacted isolated technical receipts, active-window resource sampling]
key-files:
  created: [.planning/quick/261202-kj6-phase-56-receipt-accuracy-perform-change/261202-kj6-SUMMARY.md]
  modified:
    - backend/tools/deterministic_zip64_d11_observations.py
    - backend/tools/measure_deterministic_zip64_delivery.py
    - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-PRE-UAT-EVIDENCE.md
    - .planning/phases/56-za-fortsetzbare-zip-downloads-ohne-vollarchiv-cache/56-VERIFICATION.md
key-decisions:
  - "Treat source-change proof as a conditional Range resume using the original strong ETag."
  - "Publish RSS only when sampled while all bounded streams remain open."
  - "Publish no-cache evidence only from redacted inventories of owned isolated locations."
requirements-completed: []
completed: 2026-12-02
---

# Phase 56 Quick 261202-kj6: Accurate D-11 Receipt Summary

**Replaced three overclaimed D-11 observations with one final isolated receipt that measures the resume request, active-window RSS, and cache inventories directly.**

## Accomplishments

- Issued the post-mutation resume request with `Range: bytes=4294967296-4294967551` and the pre-mutation strong ETag in `If-Range`; it returned `409 manifest_source_changed` with zero mixed bytes.
- Held four isolated range streams open while recording four backend RSS samples. All returned `206`, descriptors returned to baseline 11, and the measured peak was 28940 KiB.
- Inventoried isolated app ZIP-cache, app upload-temp, proxy cache, and proxy-temp locations before and after traffic. Every redacted count and byte total was zero, and retained archive output fails the harness.
- Published only the final successful receipt facts. Browser and test-suite claims remain absent, and all browser rows remain pending.

## Verification

- `compileall` for both harness modules passed with a disposable Python bytecode cache.
- `trunk check` for both harness modules passed.
- The final disposable >4 GiB non-zero ZIP64 run passed migrations, extraction hashes, conditional ranges, D-11 observations, and cleanup of the root plus Compose volumes.
- `git diff --check` passed.

## Deviations from Plan

### Auto-fixed Issues

1. [Rule 1 - Bug] Corrected the concurrent worker's keyword-only `headers` argument.
   - **Issue:** The first three isolated attempts stopped at the worker barrier before evidence publication.
   - **Fix:** Passed the range headers by keyword and verified the isolated API transfer capacity is four for the active-window scenario.
   - **Result:** The final receipt recorded four concurrent `206` streams and four in-window RSS samples.

2. [Rule 2 - Correctness] Removed a leftover text-only server-cache statement.
   - **Issue:** It was not an inspected cache result and could be misread as a hardcoded cache claim.
   - **Fix:** Kept only the measured, redacted inventory in the receipt and ran the final proof again.

## Known Stubs

None.

## Next Phase Readiness

The D-11 technical evidence is accurate. Firefox, Chromium, enhanced folder download, and unsupported-browser acceptance remain pending in `56-UAT.md`.

## Self-Check: PASSED

- The two harness modules and both evidence records exist with the final receipt facts.
- The final receipt reported root and Compose-volume cleanup.
- Temporary receipt files were removed after publication.
