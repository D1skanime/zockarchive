---
quick_id: 261207-qww
status: incomplete
blocked: true
---

# Regression contracts handoff

## Status

Blocked by an accepted-contract production gap. No product code was changed.

## Product finding

`backend/handler/metadata/provider_media_projection.py` projects LaunchBox
`Box - Front`, `Box - Front - Reconstructed`, `Fanart - Box - Front`, 3D-box
and poster entries, but does not project `Box - Front Cover`. The required
LaunchBox projection contract therefore cannot pass through a test-only
correction. The provider projection test remains unchanged so it continues to
detect the missing accepted role instead of weakening the contract.

## Completed targeted evidence

- The seven named frontend test files passed: 77 tests passed.
- The targeted Phase-34 MariaDB socket harness completed with exit code 0 after
  test-local `fs_path` and current refresh-result tuple fixture updates. Its
  cleanup and source-immutability checks passed.
- No complete frontend, backend, or ki-run regression was started.

## Pending test-local work

Nine test files have uncommitted local corrections for the remaining accepted
contracts. They intentionally remain uncommitted until the required
`Box - Front Cover` production fix has received its post-UAT approval:

- `backend/tests/endpoints/roms/test_rom.py`
- `backend/tests/endpoints/sockets/test_scan.py`
- `frontend/src/v2/components/GameDetails/MediaManagementComposites.test.ts`
- `frontend/src/v2/components/GameDetails/MediaTab.test.ts`
- `frontend/src/v2/components/GameDetails/useArtworkMedia.test.ts`
- `frontend/src/v2/composables/useOwnedMediaRefresh/index.test.ts`
- `frontend/src/v2/config/project-locales.test.ts`
- `frontend/src/v2/sourceMutationControls.test.ts`
- `frontend/src/v2/sourceMutationInventory.test.ts`

The historic ten backend baseline skips were not changed and no new skip or
suppression was introduced.
