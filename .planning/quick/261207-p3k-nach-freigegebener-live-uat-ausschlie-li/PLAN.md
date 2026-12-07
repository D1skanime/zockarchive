---
quick_id: 261207-p3k
status: in-progress
type: quick
branch: ki/za-261207-60f7
base_head: ade0592c9
---

# Add direct Phase 62 post-UAT regression tests

## Goal

Capture the accepted Phase 62 Hero, provider-media, association, upload-error,
outcome, and PC-Cover provenance behavior with direct automated logic tests.
Only tests and planning/documentation artifacts may change. No product source,
API contract, locale, Storybook component, browser harness, provider request,
media mutation, Docker resource, merge, push, or release is permitted.

## Accepted evidence and scope

- Root accepted Hero presentation, animated WebP import/reload, the German
  10-MiB upload response, quota-preserving refreshes, provider outcomes, and
  response-backed PC Cover provenance. These tests protect that accepted
  behavior; they do not revisit the browser UAT.
- Phase 62 changed the shared provider admission/publisher
  (`provider_media_refresh.py`), Hero validation/storage and selection
  endpoints, ScreenScraper exact-title and unlink policy, upload-size
  middleware and frontend error handling, outcome formatting, and the PC-Cover
  target data contract.
- This is ZA, not Team4S. No new or converted Team4S base/composite component
  exists in this scope, and no ZA Storybook requirement exists. Create no
  stories. Record this deliberate exclusion in the summary.
- Never add click, pointer, mouse, render snapshot, browser, or visual tests.
  Exercise Python handlers/endpoints with arguments and mocked boundaries, and
  TypeScript composables/pure functions directly.
- The PC Cover provenance display helper remains private in
  `PcCoverMediaTab.vue`; its owner-data mapping is an interface contract, not a
  public function. Do not change product code merely to export it. Cover its
  direct typed target contract only if a meaningful non-render test can do so;
  otherwise record the boundary and preserve Root's accepted UAT evidence.

## Execution plan

1. **Add direct provider admission, truthful outcomes, and provider-association
   contracts.**
   - Files: `backend/tests/handler/metadata/test_rom_media.py` and new focused
     `backend/tests/handler/metadata/test_ss_provider_selection.py`.
   - Extend the existing mock-bound `refresh_provider_media_inventories` seam
     with deterministic `selection_seed`/`chooser` inputs. Verify all five
     roles, a full active role, under-filled admission, reusable inventory,
     suppression, provider-balanced primary ordering, and the bounded fallback
     after a real download/publication failure. Assert that only a candidate
     newly present after publication receives `added`; already active rows are
     `present`, suppressed candidates are `suppressed`, and capacity-skipped or
     unattempted candidates never inflate `added`. Keep every download mocked.
   - Add pure direct contracts for `accept_matching_ss_rom`,
     `detach_ss_provider`, and `update_ss_provider`: exact normalized title
     accepts a selected record, `Diablo IV` rejects the `Diablo II` record,
     unlink clears only ScreenScraper identity/inventory/manual source while
     retaining other-provider metadata, and an unchanged association performs
     no lookup. Do not call a real ScreenScraper service.
   - Run only these two backend test files plus scoped `trunk check --no-fix`
     on them.

2. **Add direct Hero storage/endpoint and upload-limit contracts.**
   - Files: `backend/tests/handler/filesystem/test_resources_handler.py`,
     `backend/tests/endpoints/roms/test_media.py`, and
     `backend/tests/handler/middleware/test_upload_size_middleware.py`.
   - Use fixture bytes and a mocked storage boundary to prove static image and
     animated WebP Hero payloads retain their detected MIME/extension and bytes
     through `store_owned_media_image`; cover WebM only if the existing
     validator supports its test fixture without a live decoder. Also prove
     invalid visual bytes and the unchanged 10-MiB cap reject safely.
   - Exercise `select_hero_media` through its endpoint contract for select,
     clear, stale version/conflict, and invalid/non-Hero target behavior.
     Exercise the upload endpoint and middleware independently: both 413 paths
     return the structured `media_too_large` code and `limit_bytes`, while an
     invalid visual payload remains its distinct validation error. Do not
     allocate a 46-MiB file or write persistent media.
   - Run only these three backend test files plus scoped `trunk check --no-fix`
     on them.

3. **Add frontend function/composable contracts without component interaction.**
   - Files: new
     `frontend/src/v2/utils/providerMediaOutcomes.test.ts`, new
     `frontend/src/v2/components/GameDetails/useOwnedMediaMutation.test.ts`,
     and, if direct hook coverage is not already supplied by the latter, new
     `frontend/src/v2/components/GameDetails/useHeroMedia.test.ts`.
   - Test `providerMediaOutcomeMessage`, response decoding, and scan-stat
     decoding directly for all six server outcomes, empty payloads, and
     URL-free translated summary ordering. Mount a minimal no-render composable
     harness only to call `useOwnedMediaMutation`/`useHeroMedia` functions;
     do not trigger component events. Verify a nested endpoint 413, middleware
     top-level code, and status-only 413 resolve to
     `rom.owned-media-upload-too-large`; invalid media remains the generic
     validation key, progress/state is reset, and a Hero selection/upload uses
     the existing role/version request contract.
   - Do not add a `PcCoverMediaTab` render test or a click test. If the target
     contract can be asserted as a pure typed fixture without rendering, add it
     adjacent to `pcCoverMediaTarget.ts`; otherwise leave it unchanged and
     explain in the summary that accepted live UAT covers the private display
     helper while no product export was allowed.
   - Run only the new frontend test files with Vitest, then frontend typecheck.

4. **Record the post-UAT test evidence and commit only permitted files.**
   - Files: `.planning/quick/261207-p3k-nach-freigegebener-live-uat-ausschlie-li/SUMMARY.md`
     and `.planning/STATE.md`.
   - Inspect the final diff to confirm it contains only `backend/tests/**`,
     `frontend/src/**/*.test.ts`, and planning/documentation files. Record the
     exact targeted commands/results, any one-time non-timeout failure and its
     correction, the intentional no-Storybook decision, and the PC-Cover seam
     decision. Do not run a full backend/frontend suite or full regression.
   - Commit the test and planning files with a concise German commit message.
     The later ki-run regression gate remains responsible for full-suite
     coverage.

## Acceptance

- Direct tests protect quota ten, seeded/provider-balanced admission, bounded
  fallback, suppression/reuse, and truthful provider outcome counters without
  provider I/O.
- Direct tests protect Hero static/animated validation and storage, Hero
  endpoint selection/error paths, and both structured 413 upload boundaries.
- Direct tests protect ScreenScraper title safety/unlink isolation and frontend
  outcome/upload-error logic without simulated UI interactions.
- No production code, Storybook story, browser test, snapshot, click test, or
  full suite changes during this post-UAT task.

## Handoff

Create `SUMMARY.md` only after the targeted tests and scoped lint/typecheck
pass, the permitted-file diff has been reviewed, and the commit exists. State
that full regression remains for ki-run.
