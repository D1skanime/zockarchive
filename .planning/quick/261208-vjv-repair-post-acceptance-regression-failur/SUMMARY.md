---
quick_id: 261208-vjv
status: complete
---

# Summary

## Result

Repaired the two post-acceptance regression-test contracts without changing
production code.

## Changes

- The Match ROM dialog language-flow test now emits the extracted toolbar's
  public search and search-text events directly instead of reaching into the
  removed internal text-field implementation.
- The storage-policy test now asserts that a metadata-only update with an
  unchanged cover URL does not invoke cover retrieval, while still verifying
  the metadata update and manual-resource behavior.

## Verification

- `frontend/src/v2/components/Dialogs/MatchRomDialog.test.ts`: 22 tests passed.
- `tests/endpoints/test_storage_policy_denials.py::test_update_rom_same_fs_name_keeps_metadata_and_owned_resources`:
  1 test passed in the disposable Phase-34 MariaDB harness.
- Trunk check passed for both changed test files.
- No full test suite, browser interaction, external provider request, or
  production-code change was made.
