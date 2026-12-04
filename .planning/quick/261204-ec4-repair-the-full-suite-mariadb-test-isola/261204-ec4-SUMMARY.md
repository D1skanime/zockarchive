---
id: 261204-ec4
slug: repair-the-full-suite-mariadb-test-isola
status: complete
job_id: 261203-57ce
phase_dir: .planning/phases/58-za-ps3-scanabbr-che-und-doppelte-katalogeintr-ge-nach-umbene
---

# Repair MariaDB read-context regression expectation

## Completed

- Corrected two obsolete test expectations in
  `backend/tests/handler/storage/test_read_context.py`. An
  `UnsafeSymlinkError` now requires the established
  `UnsafeMappedContentError`, including `unsafe_storage_content` and `unsafe`.
- No product code, skip marker, or assertion weakening was added.

## Verification

- `python3 backend/tools/phase34.py backend --dialect mariadb tests/handler/storage/test_read_context.py -q`
  completed with 17 passed, 0 failures, and 0 skips in the isolated MariaDB
  test database.
- `trunk check backend/tests/handler/storage/test_read_context.py` and
  `git diff --check` completed without issues.

## Gate07 accounting

- The log has eight distinct MariaDB runner IDs. Its three actual skip-bearing
  shard summaries are 2, 7, and 1 skips, totaling 10.
- The first shard's `2 skipped` summary is printed again in the top-level
  failure traceback, which explains the misleading count of 12 when duplicate
  details are added. The full regression is not claimed green.
- The four explicitly approved deferred scanner-mock failures remain untouched.
  This quick task repairs only the two stale storage safety expectations.
