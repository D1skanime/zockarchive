---
quick_id: 261206-hek
title: Reconcile Phase 60 historical regression evidence
status: complete
completed: 2026-12-06
---

# Quick 261206-hek Summary

This reconciliation intentionally ran no tests. The user directed that already
green target evidence must not be repeated and that no full regression may be
started. Original logs remain in the job folder and are indexed by the
job-folder evidence manifest.

## Original failures and their green targeted successors

| Original failed node ID | Original evidence | Correction and green evidence |
| --- | --- | --- |
| `tests/adapters/test_scan_provider_diagnostics.py::test_libretro_404_listing_becomes_provider_unavailable_warning` | Gate 09 `pytest-mariadb.log` | `81da4a80b`, targeted Phase-34 MariaDB run, 1 passed, 0 failures, 0 skips. |
| `tests/endpoints/sockets/test_scan_inventory_count.py::test_scan_total_counts_only_requested_rom_ids` | Gate 09 and Gate 10 `pytest-mariadb.log`, Gate 11 stopped at the same error | `b7ab4a41a`, exact target 1 passed and directly affected module 9 passed, both 0 failures and 0 skips. |
| Nine `TestCollectAssets` IDs in `tests/utils/test_pegasus_exporter.py` | Gate 09 and Gate 10 `pytest-mariadb.log` | `41c528252`, targeted file run, 26 passed, 0 failures, 0 skips. |

The Pegasus IDs are `test_empty_when_no_paths`, `test_core_media`,
`test_gamelist_metadata`, and the six reported `test_ss_metadata` cases for
`box3d_path`, `box2d_back_path`, `logo_path`, `physical_path`, `fanart_path`,
and `bezel_path`.

## Historical aggregate evidence, retained without invented detail

Gate 09 and Gate 10 `result.json` each record successful `repo-hygiene`,
`naming`, `ci-host-contracts`, `frontend-typecheck`, `frontend-unit` (1,884
tests, 0 skips), and `trunk-check` steps. Their MariaDB logs also contain six
successful aggregate console summaries. The logs do not embed a Git `HEAD`,
nor do they persist enough per-shard JUnit data to map every summary to an
individual shard. They are retained only as aggregate historical evidence, not
as an asserted per-test or per-shard result at the current revision.

Gate 11 is a later interrupted run. It repeats the then-unfixed scan fixture
failure and includes only the successful portions written before interruption.
It is not used as the sole or replacement evidence source.

## Skip matrix

The apparent `19` was `9 + 9 + 1`: the failed shard's 9-skip summary appears
once as pytest output and once in the runner's re-raised output, plus one
separate baseline skip. The nine duplicated historical skips are seven tests
explicitly marked `Superseded by bounded external denial matrix` in
`tests/endpoints/roms/test_files.py`, plus the absent mock GameCube and Wii RVZ
fixture tests in `tests/utils/test_rvz_hasher.py`. `b7ab4a41a` ran those exact
nine node IDs through Phase-34 and confirmed 9 documented skips, 0 failures.
No skip, baseline, assertion, or runner configuration was changed.

## Change-boundary check

Gate 10 completed at 2026-12-06 16:09 UTC. The subsequent commits are:

- `41c528252`: Pegasus test fixture and GSD files only.
- `b7ab4a41a`: scan test fixture and GSD files only.

`81da4a80b` predates Gate 10 and changes the Libretro service plus its direct
test; Gate 10 still supplied its historical aggregate evidence, while the
targeted follow-up is the current contract evidence. No unaccounted product or
test-environment change exists after Gate 10.

## Remaining tests and limits

There are no originally failed test node IDs without a targeted green
successor. No test was rerun for repetition. The remaining evidence limit is
intentional: no new full-run result exists for `b7ab4a41a`, and the retained
historic logs cannot prove a per-test or per-shard result beyond their recorded
aggregates. This is not presented as a machine-readable full-regression pass.

No browser check was performed. This agent has no authorized browser control;
the request changes no visible product behavior and Root remains responsible
for browser UAT.
