---
id: 261204-cws
slug: add-post-uat-direct-regression-coverage
status: complete
job_id: 261203-57ce
phase_dir: .planning/phases/58-za-ps3-scanabbr-che-und-doppelte-katalogeintr-ge-nach-umbene
---

# Post-UAT direct regression coverage

## Completed

- Added a real mapped `FSRomsHandler` regression proving that a mapping revision
  change before `PARAM.SFO` access propagates `StaleMappedReadError` instead of
  becoming optional missing metadata.
- Added database-backed source-directory identity regressions. A trusted missing
  descriptor owner rebinds to the same ROM for a spaces-to-dots rename, while an
  active owner, different descriptor, or absent proof cannot recover a row.

## Verification

- `python3 backend/tools/phase34.py backend --dialect mariadb tests/handler/filesystem/test_roms_handler_scan_evidence.py tests/handler/database/test_rom_source_identity_handler.py tests/handler/test_phase58_mapping_rename.py tests/handler/test_scan_mapping_identity_recovery.py -q`
  completed with 16 passed, 0 failures, 0 skips.
- `trunk check` on the two changed test files completed without issues.
- `git diff --check` completed without output.

## Existing accepted evidence

The accepted Dev/browser record remains prior evidence for same-inode rename,
idempotence, independent-copy separation, and note retention. These automated
tests do not claim a production release, production UAT, or media preservation.
The historical 7068/7069 pair remains non-destructively separate without a
previously stored unique descriptor identity.
