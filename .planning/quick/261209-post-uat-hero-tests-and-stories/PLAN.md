---
quick_id: 261209-post-uat-hero-tests-and-stories
type: execute
wave: 1
depends_on: []
files_modified:
  - backend/tests/endpoints/roms/test_media.py
  - frontend/src/v2/components/GameDetails/useHeroMedia.test.ts
  - frontend/src/v2/components/GameDetails/useHeroStageGeometry.test.ts
  - frontend/src/v2/components/GameDetails/HeroFocusPreview.stories.ts
  - frontend/src/v2/components/GameDetails/GameDetailTabRow.stories.ts
  - frontend/src/v2/components/GameDetails/GameDetailSupportColumn.stories.ts
  - .planning/quick/261209-post-uat-hero-tests-and-stories/SUMMARY.md
  - .planning/STATE.md
autonomous: true
---

# Quick Task Plan: Post-UAT Hero Behaviour Tests and Stories

**Task:** Add the narrowly scoped automated coverage that was explicitly
deferred until the accepted Phase 66 Hero, focus-editor, desktop support-rail,
and CSS-only logo-column behaviour passed Live-UAT.

## Binding scope

Root has explicitly accepted the Hero layout and its CSS-only logo column.
This quick may modify only test files, Storybook story files, and planning
artifacts. It must not modify Vue, TypeScript, Python production modules,
generated contracts, styles, tokens, fixture data, media selections, schema,
or configuration. If a test reveals that production code is needed, stop and
report the exact production-file blocker instead of changing it.

This is direct contract coverage, not browser automation. Do not add pointer,
mouse, click, screenshot, pixel, DOM snapshot, Playwright, or full-suite
tests. Exercise handlers, composables, endpoint payloads, persisted state, and
error paths by calling their public functions or HTTP endpoints directly.

The accepted CSS logo column deliberately has no JavaScript geometry contract.
Do not add tests that recreate removed `naturalWidth`, element-rectangle,
scroll, resize, observer, or cover-projection calculations. Its layout is
documented through focused Storybook variants only.

## Wave 1: Independent direct-contract coverage

1. **Cover the protected Hero-focus endpoint and persistence contract.**
   Extend `backend/tests/endpoints/roms/test_media.py` with direct HTTP
   contracts for `PUT /api/roms/{id}/media/hero/focus`, using the existing
   authenticated ROM/media fixtures. Verify a complete pair persists against
   the named active Hero and is returned in the hydrated detailed-ROM response;
   a `{null, null}` reset clears both values; an incomplete pair and
   out-of-range value are rejected by request validation; a stale expected
   version or non-Hero/inactive target returns the established conflict result.
   Assert handler-visible arguments and serialized state, not a route render.

2. **Cover the frontend Hero mutation and geometry hooks directly.**
   Extend `frontend/src/v2/components/GameDetails/useHeroMedia.test.ts` to
   invoke `saveFocus` and `resetFocus` directly. Assert the exact `romId`,
   `mediaId`, complete pair or null-pair, and expected-version arguments given
   to `romApi.setOwnedHeroFocus`; assert both flows enter the shared mutation
   lifecycle. Add the missing
   `frontend/src/v2/components/GameDetails/useHeroStageGeometry.test.ts` for
   the exported composable. Mock only viewport input and assert: invalid or
   dimensionless intrinsic media produces no style, valid dimensions preserve
   the source ratio, the 45% viewport/reservation cap wins when needed, the
   configured minimum applies only within that cap, and the token-owned output
   remains stable as the viewport changes. This is pure hook testing, not a
   component render or snapshot test.

3. **Add Storybook documentation for the newly introduced feature composites.**
   There are no new `@v2/lib` base primitives in this task. Add focused stories
   for the three new GameDetails composites, reusing existing primitives and
   synthetic data without network or mutation side effects:

   - `HeroFocusPreview.stories.ts`: stored/default focus, contained-image
     letterboxing with the visible marker, inactive-axis disclosure, saving,
     and image/WebM variants. The stories show the marker above media and the
     permission-gated editor contract; they must not simulate pointer input.
   - `GameDetailTabRow.stories.ts`: right-column tab row with neighbouring
     navigation and a compact tab set, documenting that tabs and neighbours
     remain the right-column owner.
   - `GameDetailSupportColumn.stories.ts`: metrics, HLTB, and similar-games
     support-rail states below a synthetic 270px cover lane, including an empty
     optional-data state. Keep any mocks local to Storybook and do not replace
     application providers.

   The established `MediaManagement.stories.ts` already covers `GameHeader`
   logo/fallback states and media composites. `GameHeroBanner`,
   `GameHeroHead`, `CoverColumn`, `GameHeader`, and `GameActions` are existing
   feature components whose accepted visual composition is exercised through
   the three focused new-composite stories and Root Live-UAT. Do not add a
   synthetic whole-page Storybook duplicate or alter their production CSS.

## Wave 2: Targeted verification and closeout

4. **Run only direct affected tests and static checks, then record outcomes.**
   Run exactly these focused commands, adjusting only a single named test once
   if a VM-only timing failure occurs:

   ```bash
   cd backend && uv run pytest tests/endpoints/roms/test_media.py -q
   cd frontend && npm exec vitest run src/v2/components/GameDetails/useHeroMedia.test.ts src/v2/components/GameDetails/useHeroStageGeometry.test.ts
   cd frontend && npm run typecheck
   cd frontend && npm run build
   trunk check backend/tests/endpoints/roms/test_media.py frontend/src/v2/components/GameDetails/useHeroMedia.test.ts frontend/src/v2/components/GameDetails/useHeroStageGeometry.test.ts frontend/src/v2/components/GameDetails/HeroFocusPreview.stories.ts frontend/src/v2/components/GameDetails/GameDetailTabRow.stories.ts frontend/src/v2/components/GameDetails/GameDetailSupportColumn.stories.ts
   git diff --check
   ```

   Do not run a backend/frontend full suite, Storybook interaction suite,
   Playwright, browser harness, external provider, Docker, migration, merge,
   push, or release action. Record exact files, test contracts, commands, and
   any time-limit exception in `SUMMARY.md` and the completed quick-task row in
   `.planning/STATE.md`.

## Acceptance criteria

- Direct backend tests establish complete-pair persistence/reset, validation,
  ROM/media targeting, version conflict behaviour, and hydrated response state
  for Hero focus.
- Direct frontend tests establish focus save/reset API arguments and mutation
  lifecycle plus intrinsic stage geometry guards, ratio, cap, minimum, and
  resize inputs without any click/mouse simulation or snapshots.
- Storybook records the three new feature composites. No new primitive was
  introduced; existing header/media stories remain the intentional coverage of
  unchanged existing composites. Existing per-component CSS remains where it
  owns Hero media containment, the local header contrast field, and support
  rail placement; no product CSS is changed in this quick.
- Only test/story/planning files change, all listed targeted checks pass, and
  the quick is committed with an honest Summary and STATE entry.
