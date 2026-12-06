---
quick_id: 261206-ycs
title: Repair the scan count fixture and classify reported skips
status: complete
completed: 2026-12-06
---

# Quick 261206-ycs Summary

The stopped Gate 11 follow-up was investigated without starting another full
regression. The reported scan failure was a detached test fixture, not a
runtime scan failure. The reported 19 skips are a duplicate count from a failed
CI shard, not nine new skips.

## Scan-count correction

`test_scan_total_counts_only_requested_rom_ids` passed a mapping returned from
the fixture transaction directly to `FSRomsHandler.for_mapping`. That handler
needs the `storage_root` relationship. The test now reloads it using
`MappingReadContext`, the same revision-bound mapping contract used by nearby
scan tests and production mapping reads.

```text
uv run --project backend python backend/tools/phase34.py backend tests/endpoints/sockets/test_scan_inventory_count.py::test_scan_total_counts_only_requested_rom_ids -q
```

Result: 1 passed, 0 failures, 0 skips in the disposable Phase-34 MariaDB
environment.

The directly affected module was also rerun through the same target: 9 passed,
0 failures, 0 skips.

## Skip classification

The failed shard's summary (`9 skipped`) appeared twice in Gate 10's log: once
as the pytest summary and once in the runner's re-raised command output. The
other shard reported the established single skip, so the parser counted
`9 + 9 + 1 = 19` rather than the actual baseline total of 10. No skip was added
by this branch.

The nine duplicated historical skips, all verified directly, are:

1. `test_delete_rom_file_success`, superseded by the bounded external denial matrix.
2. `test_delete_rom_file_wrong_rom_returns_404`, same superseded matrix.
3. `test_delete_rom_file_unknown_file_returns_404`, same superseded matrix.
4. `test_delete_rom_file_tolerates_missing_disk_file`, same superseded matrix.
5. `test_delete_rom_file_forbidden_viewer`, same superseded matrix.
6. `test_delete_rom_file_forbidden_without_delete_grant`, same superseded matrix.
7. `test_delete_rom_file_allowed_for_editor`, same superseded matrix.
8. `test_real_gamecube_rvz_matches_retroachievements_hash`, the intentionally
   absent mock GameCube RVZ fixture.
9. `test_real_wii_rvz_matches_retroachievements_hash`, the intentionally absent
   mock Wii RVZ fixture.

```text
uv run --project backend python backend/tools/phase34.py backend \
  tests/endpoints/roms/test_files.py::test_delete_rom_file_success \
  tests/endpoints/roms/test_files.py::test_delete_rom_file_wrong_rom_returns_404 \
  tests/endpoints/roms/test_files.py::test_delete_rom_file_unknown_file_returns_404 \
  tests/endpoints/roms/test_files.py::test_delete_rom_file_tolerates_missing_disk_file \
  tests/endpoints/roms/test_files.py::test_delete_rom_file_forbidden_viewer \
  tests/endpoints/roms/test_files.py::test_delete_rom_file_forbidden_without_delete_grant \
  tests/endpoints/roms/test_files.py::test_delete_rom_file_allowed_for_editor \
  tests/utils/test_rvz_hasher.py::test_real_gamecube_rvz_matches_retroachievements_hash \
  tests/utils/test_rvz_hasher.py::test_real_wii_rvz_matches_retroachievements_hash -q
```

Result: 9 skipped exactly for the documented historical reasons, 0 failures.
No baseline, skip decorator, assertion, fixture data, or CI orchestrator was
changed.

## Prior corrections retained

- `81da4a80b` already proved the Libretro 404 retained-media warning contract
  with a targeted Phase-34 run.
- `41c528252` already proved the Pegasus fixture contract with 26 targeted
  Phase-34 tests, 0 failures, 0 skips.

No full regression was started. The coordinator may proceed only with its
separate corrected skip accounting, not by treating the duplicated count as a
product skip regression.
