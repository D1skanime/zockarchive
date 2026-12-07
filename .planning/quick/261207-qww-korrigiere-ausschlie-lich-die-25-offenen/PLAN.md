---
quick_id: 261207-qww
status: in-progress
type: quick
branch: ki/za-261207-60f7
base_head: 8d41497e8
---

# Correct only the 25 frontend and 10 backend open regression contracts

## Goal

Align the documented open regression tests with the accepted Phase 62 behavior,
without changing production code, suppressions, test identities, or recovered
checkpoint evidence. The immutable frontend recovery report is retained as 1,869
passed and 25 failed cases. The backend checkpoint is retained as 5,540 passed,
10 failed cases, and exactly 10 baseline skips.

## Guardrails

- Modify only existing test files and this Quick task's `SUMMARY.md`/`STATE.md`.
  Do not change application, generated-contract, locale, fixture baseline,
  regression-checkpoint, or ki-run files.
- Preserve every existing test name and parameterized-name group. The three
  already-passing identically named `useOwnedMediaMutation` cases stay unchanged.
- Do not add, remove, or broaden a skip. The ten recorded backend baseline skips
  remain exactly the identities in the existing checkpoint.
- Run only the named failing test files. On an individual non-timeout failure,
  correct the matching test locally and rerun only that file or the identical
  parameterized-name group. Do not start a frontend, backend, or ki-run full suite.
- If a stated behavior cannot be expressed by a test-only correction, stop and
  report the precise production-code change needed for a post-UAT correction.

## Execution plan

1. **Repair the two frontend source-authority contracts.**
   - Files: `frontend/src/v2/sourceMutationControls.test.ts` and
     `frontend/src/v2/sourceMutationInventory.test.ts`.
   - Update the route-source assertion to inspect the extracted legacy ROM API
     adapter that now owns `refreshOwnedMedia`, rather than looking for that
     route in the old API module. Extend the semantic mutation authority table
     narrowly for `setActiveOwnedHero`, its existing `PUT
     /roms/{rom_id}/media/hero` route, and its owned-media/database authority.
     Keep the existing fail-closed behavior for unknown mutation calls and do
     not grant any source-library write capability.
   - Verify: from `frontend/`, run
     `npm exec vitest run src/v2/sourceMutationControls.test.ts src/v2/sourceMutationInventory.test.ts`.
   - Done: both recovered failing identities pass and all existing authority
     rejection assertions remain present.

2. **Reconcile the eighteen justified ROM-locale digests.**
   - Files: `frontend/src/v2/config/project-locales.test.ts`.
   - Recompute and replace only the `rom` digest contracts for the eighteen
     supported locale entries after manually comparing the accepted media keys
     (Hero labels, provider outcomes, upload-limit copy, and Cover provenance)
     with the Phase 62 feature diff. Do not alter locale data or unrelated
     namespace digests, and retain the branded-key, interpolation, and
     translation assertions.
   - Verify: from `frontend/`, run
     `npm exec vitest run src/v2/config/project-locales.test.ts`.
   - Done: all eighteen original parameterized locale cases retain their names
     and pass only with reviewed, feature-derived hashes.

3. **Update accepted media-card and tab contracts.**
   - Files: `frontend/src/v2/components/GameDetails/MediaManagementComposites.test.ts`
     and `frontend/src/v2/components/GameDetails/MediaTab.test.ts`.
   - Expand the existing preview assertion to accept the approved static-image
     and animated-video preview paths without snapshots or simulated pointer
     input. Update the MediaTab navigation expectation from eight to nine tabs
     and assert the Hero tab's existing ID/control relationship while retaining
     mounted-owner and query-state checks.
   - Verify: from `frontend/`, run
     `npm exec vitest run src/v2/components/GameDetails/MediaManagementComposites.test.ts src/v2/components/GameDetails/MediaTab.test.ts`.
   - Done: only the static accepted media-card/tab contract changes; no render
     snapshot or click/mouse simulation is introduced.

4. **Correct artwork mutation and refresh-result error contracts.**
   - Files: `frontend/src/v2/components/GameDetails/useArtworkMedia.test.ts`
     and `frontend/src/v2/composables/useOwnedMediaRefresh/index.test.ts`.
   - Shape the 409 fixture as the real structured provider catalog conflict so
     canonical reload and warning remain limited to that error. Keep generic
     409 distinct. Assert the real server-provided upload message instead of
     forcing the generic fallback. Update the successful owned-media refresh
     result to include its `providerMediaOutcomes` return contract, retaining
     the original error and canonical-recovery cases.
   - Verify: from `frontend/`, run
     `npm exec vitest run src/v2/components/GameDetails/useArtworkMedia.test.ts src/v2/composables/useOwnedMediaRefresh/index.test.ts`.
   - Done: the four named affected contracts pass with fixtures that reflect
     the accepted structured response shapes, without weakening generic-error
     coverage.

5. **Repair the two socket media-refresh fixtures.**
   - Files: `backend/tests/endpoints/sockets/test_scan.py`.
   - Add the required `fs_path` value to only the two existing mock ROM objects
     that exercise media-only refresh of already known ROMs. Keep their scan
     selection and no-filesystem-identification assertions unchanged.
   - Verify: from repository root, run
     `python3 backend/tools/phase34.py backend --dialect mariadb --timeout 300 backend/tests/endpoints/sockets/test_scan.py`.
   - Done: exactly the two recovered `fs_path` failures pass; no fixture is
     converted into a skip and no scanner behavior is changed.

6. **Reconcile strict ScreenScraper metadata-ID fixtures.**
   - Files: `backend/tests/endpoints/roms/test_rom.py`.
   - Replace only the fabricated `33333` association fixtures with correctly
     title-matching ScreenScraper records and response fields that the strict
     matcher permits to persist. Preserve separate coverage for handler-disabled
     persistence, raw metadata, and multiple-provider IDs. Explicitly retain
     the Diablo IV versus Diablo II negative boundary rather than restoring a
     permissive continuation.
   - Verify: from repository root, run
     `python3 backend/tools/phase34.py backend --dialect mariadb --timeout 300 backend/tests/endpoints/roms/test_rom.py`.
   - Done: the five listed metadata/ID failures pass through strict matching,
     and incorrect title associations remain rejected.

7. **Update provider media projection contracts.**
   - Files: `backend/tests/handler/metadata/test_provider_media_projection.py`.
   - Extend expected mappings with the deliberate `url_heroes` projection key
     for ScreenScraper, LaunchBox, and Libretro. For LaunchBox, preserve the
     accepted `Box - Front` projection from the original fixture while retaining the assertions that
     unrelated roles are not projected. Do not change provider logic or fixture
     suppression.
   - Verify: from repository root, run
     `python3 backend/tools/phase34.py backend --dialect mariadb --timeout 300 backend/tests/handler/metadata/test_provider_media_projection.py`.
   - Done: all three projection identities express the accepted role mapping
     and detect any newly broadened unrelated provider role.

8. **Record targeted evidence and commit the test-only correction.**
   - Files: `.planning/quick/261207-qww-korrigiere-ausschlie-lich-die-25-offenen/SUMMARY.md`
     and `.planning/STATE.md`.
   - Run one combined targeted frontend command containing the seven affected
     files, then one Phase-34 MariaDB command containing the three backend test
     files only. Run `git diff --check` and inspect the final diff, confirming
     that it contains only those ten test files and Quick planning artifacts.
     Record exact commands, results, the unchanged checkpoint counts, and the
     absence of added skips. Commit with a concise German message.
   - Verify: `git diff --check`; `git status --short`; the two targeted commands
     above return success.
   - Done: the 25 frontend and 10 backend checkpoint identities are corrected
     by test-local changes, artifacts are complete, and the full regression is
     left to ki-run.

## Acceptance

- All seven frontend test files preserve the recovered identities and cover the
  accepted Hero, refresh, upload, authority, locale, and media-tab contracts.
- All ten backend failures are resolved in their existing fixture/expectation
  files, with strict ScreenScraper title safety and provider projection scope
  retained.
- Exactly ten historic backend baseline skips remain, with no new skip or
  production code change.
- The Quick summary documents only targeted runs; no replacement full regression
  is claimed.
