---
quick_id: 261207-hun
status: blocked
job_id: 261206-b825
---

# Targeted regression recovery

## Completed

- Corrected the deterministic admission fixture to rank numeric logo IDs, not
  their lexicographic byte representation.
- Updated media-refresh and suppression tests to patch the actual publisher
  owner after the Phase 61 extraction. The public `rom_media` facade remains
  the initial import; the test retrieves its already loaded implementation
  module to avoid creating a new circular-import path.
- Kept the IGDB snapshot contract honest: an absent provider logo field is not
  fabricated as an empty inventory entry.
- Updated the media navigation contract from seven to eight tabs, retaining
  its existing screenshot ARIA and query-state assertions.

## Targeted evidence

- `npm test -- --run src/v2/components/GameDetails/MediaTab.test.ts`: 4 passed.
- The disposable Phase 34 MariaDB target passed exactly these six pre-existing
  node IDs: the admission contract, four `test_rom_media.py` failures, and
  `test_suppression_generic_delete_during_download`.
- Scoped `trunk check` and `git diff --check` passed.
- Existing `gate-08-full/` and `regression/` artifacts were read only and
  remain untouched. No full frontend or backend regression was restarted.

## Historical skip provenance

The JUnit evidence accounts for exactly ten skips:

1. `test_delete_rom_file_allowed_for_editor`
2. `test_delete_rom_file_forbidden_viewer`
3. `test_delete_rom_file_forbidden_without_delete_grant`
4. `test_delete_rom_file_success`
5. `test_delete_rom_file_tolerates_missing_disk_file`
6. `test_delete_rom_file_unknown_file_returns_404`
7. `test_delete_rom_file_wrong_rom_returns_404`
8. `TestExtractCHDHash::test_extract_chd_hash_permission_error`
9. `test_real_gamecube_rvz_matches_retroachievements_hash`
10. `test_real_wii_rvz_matches_retroachievements_hash`

The first seven are JUnit skips with reason `Superseded by bounded external
denial matrix`; they are not failures. The CHD case is skipped because root
bypasses file permission bits. The two RVZ cases are skipped because their
respective mock fixture is absent.

## Remaining external blocker

The raw Vitest report has 505 suites and 1,887 assertions, including allowed
absolute checkout paths below `src/`, `test/`, and `scripts/`. The current
`/home/d1sk/ki-run/ki/regression_reports.py::vitest_cases` normalizes only
`/src/` and then rejects all other paths with `Unsichere Vitest-Testdatei`.
The minimal correct runner fix is to normalize the three known project-relative
roots while still rejecting empty paths and `..` components, with direct parser
coverage for accepted roots and traversal rejection. That source is outside
the permitted ZockArchive checkout, so no product-level workaround was made.

## Resumed follow-up handoff

Parser maintenance has since parsed the unchanged raw report read-only as
1,886 passed, one failed, and zero skipped. The only failure is the exact
`MediaTab.test.ts` identity already corrected by this task. Before importing
that report into `regression/frontend-unit/tests.json`, the runner needs one
additional narrow mapping in `correctable_test_files`: decode its JSON test
key, require a non-empty test name, call `vitest_path`, and map only that
validated path to `frontend/<path>`. A matching runner unit test must assert
that this identity produces only `frontend/src/v2/components/GameDetails/MediaTab.test.ts`.
The workspace rejected writes to `/home/d1sk/ki-run`; the runner patch, its
test, the permanent raw-report checkpoint, and final merge are therefore still
pending under the already granted runner-maintenance scope.
