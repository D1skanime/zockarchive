---
quick_id: 261206-ug4
subsystem: backend metadata
tags: [ps3, screenscraper, serial-selection]
requires:
  - quick: 261206-uay
    provides: PS3 Title-ID conflict evidence suppresses exact provider probes
provides:
  - PS3 ScreenScraper exact-serial candidate selection owned by sony_serials
affects: [ScreenScraper, PS3 metadata matching]
tech-stack:
  added: []
  patterns: [platform-gated provider serial candidate policy]
key-files:
  created: [261206-ug4-SUMMARY.md]
  modified: [backend/handler/metadata/sony_serials.py, backend/handler/metadata/ss_handler.py]
key-decisions:
  - "Conflict evidence returns no exact ScreenScraper serial before explicit caller input is considered."
  - "Explicit IDs remain unchanged, while filename evidence continues through extract_ps3_serial."
metrics:
  duration: 7min
  completed: 2026-12-06
---

# Quick Task 261206-ug4 Summary

**PS3 ScreenScraper exact-serial selection now lives beside Sony serial parsing, preserving conflict suppression and all existing provider fallbacks.**

## Accomplishments

- Added a typed, platform-gated candidate helper to `sony_serials.py`.
- Moved conflict precedence before explicit Title-ID handling and retained filename canonicalization through `extract_ps3_serial`.
- Kept exact-hit, exact-miss, `ps3_serial_only`, hash, and name fallback control flow in `SSHandler.get_rom()` unchanged.

## Validation

- `trunk check backend/handler/metadata/sony_serials.py backend/handler/metadata/ss_handler.py` passed with no issues.
- `awk 'NF && $0 !~ /^[[:space:]]*#/ {count++} END {print count}' backend/handler/metadata/ss_handler.py` returned `384`, below the 450-line limit.
- Source inspection confirmed the handler delegates to the helper, the helper checks conflict before explicit input, and the filename branch delegates to `extract_ps3_serial`.
- `git diff --check` passed.
- No tests were created, changed, or run. No browser, provider, service, database, container, or production resource was used.

## Documentation Decision

`docs/BACKEND_ARCHITECTURE.md` was not changed. Its existing PS3 contract already documents conflict suppression, exact-first matching, and fallback behavior; this task only moved the unchanged local selection rule. The helper docstring records the provider-authorization invariant at its new owner.

## Deviations from Plan

None - plan executed exactly as written.

## Self-Check: PASSED

- Confirmed both production files and this summary exist before the atomic commit.
- Confirmed no unrelated files were staged.
