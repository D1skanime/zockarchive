---
quick_id: 261207-qww
status: complete
blocked: false
---

# Regression contracts resumed

## Status

The earlier blocker was based on an incorrect reading of the unchanged
LaunchBox fixture. No product code is required.

## Product finding

`test_launchbox_projects_background_and_clear_logo_without_other_roles` has
always supplied `Box - Front`, not `Box - Front Cover`. Its old empty-cover
expectation predates the accepted LaunchBox Cover projection. The resumed test
keeps the original input and identity, asserts the accepted `Box - Front`
cover output, excludes all unrelated roles, and keeps its original explicit
empty `url_heroes` expectation. No invented provider input was added.

## Completed targeted evidence

- The seven named frontend test files passed: 77 tests passed.
- The targeted Phase-34 MariaDB socket harness completed with exit code 0 after
  test-local `fs_path` and current refresh-result tuple fixture updates. Its
  cleanup and source-immutability checks passed.
- The targeted semantic Hero-authority test ran with the seven frontend test
  files and passed.
- No complete frontend, backend, or ki-run regression was started.

## Completed test-local corrections

- The extracted provider-media route and Hero selection authority now point at
  their existing ownership sources in the source-inventory contracts.
- The eighteen accepted ROM and scan locale digests include only the Phase 62
  media keys.
- Existing media-card, Hero-tab, structured catalog-conflict, upload-message,
  and refresh-outcome contracts now match the accepted interfaces.
- Socket mocks include the required existing-ROM paths and return the current
  refresh tuple.
- Strict ScreenScraper fixtures use a title-matching record, while the strict
  product behavior remains unchanged.
- Provider projections assert the new `url_heroes` key and the accepted
  original-fixture `Box - Front` Cover output without invented provider roles.

## Targeted verification

- `cd frontend && npm exec vitest run src/v2/sourceMutationControls.test.ts src/v2/sourceMutationInventory.test.ts src/v2/config/project-locales.test.ts src/v2/components/GameDetails/MediaManagementComposites.test.ts src/v2/components/GameDetails/MediaTab.test.ts src/v2/components/GameDetails/useArtworkMedia.test.ts src/v2/composables/useOwnedMediaRefresh/index.test.ts`
  completed with 77 passed tests, including the Hero-authority test.
- `python3 backend/tools/phase34.py backend --dialect mariadb --timeout 300 tests/endpoints/sockets/test_scan.py tests/endpoints/roms/test_rom.py tests/handler/metadata/test_provider_media_projection.py`
  rechecked the ten open backend identities. The first targeted attempt exposed
  two omitted empty `url_heroes` expectations. The required rerun of only
  `tests/handler/metadata/test_provider_media_projection.py` passed 4 tests
  with Phase34 cleanup and source-immutability confirmation.
- `git diff --check` passed.

The immutable pre-correction recovery checkpoint remains 1,869 frontend passed
and 25 open identities, plus 5,540 backend passed, 10 open identities, and
exactly 10 historic baseline skips. No new skip, suppression, product-code change,
browser, Docker, or provider action was introduced. No full regression was
started; ki-run remains the authoritative full-regression runner.
