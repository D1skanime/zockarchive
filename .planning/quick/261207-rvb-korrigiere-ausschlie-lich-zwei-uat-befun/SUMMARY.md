---
quick_id: 261207-rvb
status: complete
completed: 2026-12-07
---

# Correct only two UAT-reviewed regression-test contracts Summary

## Outcome

The ScreenScraper endpoint contract again proves that an unconfirmed lookup is
not bound, while preserving other persisted provider associations. The Hero
selection authority assertions now live inside the recovered semantic-closure
identity instead of adding a new Vitest identity.

## Changes

- Renamed exactly one backend key from
  `test_update_rom_ss_id_persists_when_handler_disabled` to
  `test_update_rom_rejects_unconfirmed_ss_id`.
- Restored `SSRom(ss_id=None)`, asserted the successful safe response with
  `ss_id` null, retained existing IGDB and LaunchBox IDs, and kept the lookup
  assertion. The recognized-title positive ScreenScraper test is unchanged.
- Moved the Hero `PUT /roms/{rom_id}/media/hero` authority assertions into
  `final active v2 semantic mutation closure inventories every production v2 module and reachable API service` and removed only the additional wrapper.

## Verification

- Phase34 MariaDB adapter: the renamed backend target passed, 1 passed.
- Exact Vitest name filter: the recovered frontend closure target passed, 1
  passed with 23 filter skips.
- `git diff --check` passed.

## Regression Context

The immutable recovery context remains unchanged: 1,869 frontend passes plus
25 open identities, 5,540 backend passes plus 10 open identities, and exactly
10 historical baseline skips. No checkpoint artifacts, product files, browser,
provider, Docker, or full regression run were changed or started.

## Deviations

The first npm invocation forwarded the Vitest filter as npm configuration and
ran the single affected file's 24 tests. It did not run a suite. The exact
filter was immediately rerun with `npm exec --`, producing the scoped result
recorded above.

## Self-Check: PASSED

Only the two authorized test files and this Quick task's planning artifacts are
included in the final diff.
