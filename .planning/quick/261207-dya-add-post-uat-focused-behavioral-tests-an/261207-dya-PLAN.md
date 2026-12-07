---
quick_id: 261207-dya
job_id: 261206-b825
title: Add accepted Phase 61 behavioral regression coverage and media stories
status: completed
created: 2026-12-07
scope: post-uat-phase-61-tests-and-storybook
depends_on:
  - 261207-910
---

# Post-UAT Phase 61 behavioral coverage

## Confirmed boundaries

Root accepted the live UAT. This quick task may now add and execute focused
behavioral coverage for the accepted Phase 61 contracts. It must change only
test files, Storybook stories, and GSD documentation. It must not change any
runtime source, generated contract, deployment, Dev data, or test
configuration. Tests invoke handlers, endpoints, and composables directly;
they do not simulate pointer/keyboard clicks, produce snapshots, contact an
external provider, or use a full suite.

Phase 61 introduced one new composed surface, `LogoSubtab`, and converted the
`ArtworkSubtab` mutation path to the shared `useOwnedMediaMutation` contract.
The existing `MediaManagement.stories.ts` already documents the reused
primitives `MediaManagementAction`, `MediaManagementCard`, and
`MediaUploadControl`; it must now also document the actual Logo and converted
Artwork composites. No new primitive was created.

## Plan

1. **Repair the affected provider-media test contracts and add bounded-admission
   coverage.** Update only the stale tests named in Phase 61 review WR-01:
   `backend/tests/endpoints/roms/test_media.py`,
   `backend/tests/endpoints/roms/test_edit_cover_catalog.py`,
   `backend/tests/endpoints/roms/test_pc_metadata.py`,
   `backend/tests/handler/database/test_parent_cover_mutations.py`,
   `backend/tests/handler/metadata/test_rom_media.py`, and
   `backend/tests/handler/test_provider_media_suppression.py`. Every direct
   `discover_provider_media()` caller must unpack `(candidates, failures)` and
   assert the role-local failure result instead of expecting malformed input to
   raise. Add focused tests in the closest existing inventory/metadata test
   area for a valid provider response with more than 500 covers plus valid
   artwork and logos, proving role-local normalization does not discard other
   roles. Exercise the injected chooser in
   `admit_provider_media_candidates` with a deterministic ranking that selects
   a candidate beyond the first ten, limits each role to ten across providers,
   deduplicates identities, and retains existing reusable rows. Cover the
   snapshot-external and already-over-cap inventory cases as non-destructive:
   no new candidate is admitted and no historic row is deleted. Do not use
   random statistics, URLs outside fixtures, or live download transport.

2. **Test provider deletion, suppression, and endpoint authorization through
   the existing lifecycle.** Extend only
   `backend/tests/endpoints/roms/test_media.py` and
   `backend/tests/handler/test_provider_media_suppression.py` with direct
   fixtures for provider artwork and logos. Assert the authorized owned-media
   delete endpoint receives the expected version, clears the relevant active
   logo/placement state through its existing response, creates a suppression,
   and a subsequent provider refresh cannot restore that identity. Add the
   negative unauthenticated/viewer delete cases for provider artwork, retaining
   the current protected route rather than testing client visibility. Keep
   refresh, deletion, and partial-candidate failure assertions at the
   handler/endpoint boundary and do not touch production error handling.

3. **Complete direct composable mutation coverage without UI-event tests.**
   Extend `frontend/src/v2/components/GameDetails/useLogoMedia.test.ts` and
   `frontend/src/v2/components/GameDetails/useArtworkMedia.test.ts`, and add
   `frontend/src/v2/components/GameDetails/useOwnedMediaMutation.test.ts` if a
   shared-helper test is needed. Directly call upload/select/clear/delete and
   the mutation helper functions. Assert role-specific API arguments,
   confirmation cancellation and acceptance, canonical refresh, active-logo
   and placement protection, 409 recovery, generic errors, and partial upload
   failure state. Verify artwork deletion delegates to the existing generic
   owned-media deletion path for provider-origin media. Do not mount a visual
   tab, dispatch DOM events, or introduce render/snapshot assertions.

4. **Add the required component stories while preserving component boundaries.**
   Update `frontend/src/v2/components/GameDetails/MediaManagement.stories.ts`
   to import `LogoSubtab` and `ArtworkSubtab` and add static synthetic-ROM
   stories for each. The Logo story must show multiple candidates with a
   provider and upload provenance plus exactly one active title logo, and must
   show no placement controls. The Artwork story must show provider artwork
   with existing overview/background placement state and the established
   delete affordance. Reuse the existing story composition metadata and media
   composites; stories must not invoke mutations or add play/click tests. Keep
   only the existing scoped CSS in the product components for subtab layout,
   grid, responsive `data-bp` arrangement, and tokenized typography. No new
   primitive, custom token, or component CSS is justified by this test-only
   follow-up.

5. **Run only the affected targets, record evidence, and commit.** Run the
   focused MariaDB Phase 34 target for the changed metadata, inventory,
   suppression, endpoint, and PS3 test files, including
   `backend/tests/handler/metadata/test_ps3_secondary_provider_order.py` to
   retain the accepted real ScreenScraper service-call regression. Run Vitest
   only for the changed `useLogoMedia`, `useArtworkMedia`, and
   `useOwnedMediaMutation` tests. Run scoped Trunk formatting/checking and the
   frontend typecheck needed to typecheck the changed stories. Do not run a
   full backend/frontend suite, browser automation, Storybook interaction
   suite, live provider, or Dev mutation. Treat a pure time-limit outlier under
   the project policy as non-product failure, retrying only that target once.
   Write `261207-dya-SUMMARY.md`, update the Quick Tasks state entry, inspect
   the intended test/story/documentation-only diff, and make one atomic commit
   on `ki/za-261206-b825` without merge, push, or product-code edits.

## Acceptance criteria

- Controlled provider admission proves a valid oversized cover role cannot
  suppress valid artwork/logo processing, caps remain role-wide at ten, and a
  deterministic chooser can select outside the first ten without flaky odds.
- Existing retained, upload, selection, placement, suppression, partial-error,
  repeat-refresh, and protected deletion behavior is directly asserted instead
  of weakened test seams or visual event simulation.
- The PS3 service-call regression remains a real `SSHandler.get_rom` and
  orchestration test, counting `ss_service.get_game_info` serial numbers.
- `LogoSubtab` is the only newly composed component and `ArtworkSubtab` is the
  converted component with updated Storybook coverage. Reused primitives keep
  their existing story coverage; no new primitive exists.
- The resulting commit contains test files, Storybook stories, and planning
  artifacts only.
