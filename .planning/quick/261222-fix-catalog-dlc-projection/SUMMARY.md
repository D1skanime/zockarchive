---
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
status: complete
---

# Catalog DLC projection summary

## Delivered

- Existing PC components now receive an independent read-only catalog
  projection and persisted link status in the ROM detail response. A component
  never inherits, creates, or overwrites the parent ROM link.
- The Phantom Liberty detail surface and its localized editor consume the
  component projection, render catalog provenance, and expose the same
  administrator-confirmed unlink action against `component_id`.
- The scan integration can create a component link only after an exact
  component metadata identifier matches exactly one active, platform-compatible
  DLC or expansion entry. Existing accepted or rejected component decisions
  remain untouched.
- The retained DEV fixture component 20, Steam 2138330, was prepared through
  that domain linker for active `za.fixture` identity
  `22222222-2222-4222-8222-222222222222`; no raw SQL, provider request, game,
  component, or file was created.

## Verification

- Read-only runtime detail-response projection for ROM 24 component 20 returned
  the original German and English DLC fixture texts with `source=catalog`,
  accepted link state, and the independent DLC catalog identity.
- `npm run typecheck`, backend `compileall`, scoped `trunk check`, and
  `git diff --check` passed.
- No test suite, browser automation, new stack, catalog generation switch, or
  provider request ran.

## Root-UAT follow-up

1. Keep snapshot generation 2 active and open the existing Phantom Liberty DLC
   from ROM 24. Its overview and description editor must show the original ZA
   DLC fixture text and catalog provenance for German and English.
2. Activate the tombstone package. Only DLC identity
   `22222222-2222-4222-8222-222222222222` may fall back to provider or local
   text; the Cyberpunk parent link and private overrides must remain unchanged.
3. Roll back snapshot generation 2. The same DLC identity and catalog text
   must return.
4. The visible component card supports deliberate unlinking. There is no
   separate browser control for manual reacceptance; the retained fixture is
   already accepted through the protected domain path and this is not claimed as
   a browser-UAT interaction.
