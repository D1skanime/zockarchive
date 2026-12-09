---
quick_id: 261209-post-uat-hero-banner-contracts
status: complete
date: 2026-12-09
---

# Post-UAT Hero banner contracts

## Implementation

- Added direct `GameHeroBanner` contracts for image load, WebM metadata,
  persisted/default focus coordinates, and the unavailable-media error path.
  They invoke load/metadata/error handlers only, with no click, mouse, or
  snapshot testing.
- The CSS-only mobile Hero-logo padding correction introduced no handler, hook,
  endpoint, state transition, or error API. Adding a source-text selector test
  would not meet the direct-behavior testing requirement, so it was not added.

## Components and stories

- No base or composite component was created or migrated after the prior
  accepted UAT. Existing focused stories remain current for `HeroFocusPreview`,
  `GameDetailTabRow`, and `GameDetailSupportColumn`.
- Existing component CSS remains intentionally local to Hero media containment
  and focus marker placement, the right-column tab row, and support-column
  cover clearance. This quick changed no product CSS.

## Verification

- `npm exec vitest run src/v2/components/GameDetails/GameHeroBanner.test.ts src/v2/components/GameDetails/useHeroMedia.test.ts src/v2/components/GameDetails/useHeroStageGeometry.test.ts` — 10 tests passed.
- `npm run typecheck`, `npm run build`, scoped `trunk check`, and `git diff --check` passed. The build retained only existing CSS/dependency and bundle-size warnings.
- No full suite, browser automation, external service, data/media mutation,
  product-code change, merge, push, or release ran.
