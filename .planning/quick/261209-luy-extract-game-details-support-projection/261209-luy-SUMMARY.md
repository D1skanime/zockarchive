---
quick_id: 261209-luy
job_id: 261209-ffff
status: complete-awaiting-live-uat
scope: game-details-line-limit
commits:
  - 6a9f1e371
---

# Extract Game Details support projection

`GameDetails.vue` now delegates the cover-to-support clearance lifecycle to a
focused composable and is below the 450-line quality-gate limit without
changing the Hero or support-column contracts.

## Implementation

- Added `useCoverSupportClearance`, the single owner for the lower-element
  reference, cover-bottom projection, exact `max(0, coverBottom - lower.top)`
  clearance calculation, CSS custom-property binding, next-tick projection
  update, resize observation, viewport resize listener, and teardown.
- Kept `GameHeroHead` event wiring and `GameDetailSupportColumn` style binding
  unchanged in `GameDetails.vue`.
- Reduced `GameDetails.vue` from 480 to 441 physical lines.

## Verification

- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run build` passed. Existing legacy `:deep`, third-party
  `eval`, and bundle-size warnings were emitted unchanged.
- Scoped Trunk passed for `GameDetails.vue` and
  `useCoverSupportClearance.ts`.
- `git diff --check` passed.
- No tests, test suites, browser automation, providers, Docker, media/data
  changes, deployment, merge, or push occurred.

## Documentation

No architecture document changed. This is an internal extraction that keeps the
existing Game Details Hero projection data flow and component ownership intact.

## Deviations from Plan

None. A local shell path typo after a successful typecheck was corrected before
the final root-level line-count and whitespace checks; it did not change code
or verification scope.

## Live-UAT status

No new visual behavior was introduced. The existing authenticated Hero/layout
UAT remains the source of browser acceptance.

## Self-Check: PASSED

- Commit `6a9f1e371` exists.
- `GameDetails.vue` and `useCoverSupportClearance.ts` exist.
- The view has 441 lines and imports the extracted composable.
