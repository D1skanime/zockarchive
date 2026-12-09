---
quick_id: 261209-ktl
job_id: 261209-ffff
status: incomplete
scope: game-details-logo-cover-flow-lane
commits:
  - db5f92e83
---

# Game Details logo and cover flow lane

The owned game logo and the accepted 270 px cover now occupy separate rows in
the top-anchored details column, so source proportions cannot make their layout
boxes overlap.

## Implementation

- Made `CoverColumn` a one-column grid with a token-based row gap.
- Reserved a bounded logo lane at the cover column width and made the image fill
  that lane with `object-fit: contain`, preserving its aspect ratio for wide and
  tall logo files.
- Kept the cover as the following normal-flow child, without changing its
  width, Hero-stage geometry, header/action placement, tabs, background,
  no-Hero path, or mobile column width.

## Verification

- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run build` passed. Existing legacy `:deep` CSS,
  third-party `eval`, and bundle-size warnings were emitted unchanged.
- `trunk check frontend/src/v2/components/GameDetails/CoverColumn.vue` passed.
- `git diff --check` passed.
- Static inspection confirms two normal-flow grid rows with a positive
  `--r-space-3` gap. The logo has finite inline and block dimensions plus
  `object-fit: contain`; no negative positioning, transform, overlapping grid
  placement, or stacking-only correction was introduced.
- No tests or test suites, media/data changes, Docker actions, or external
  provider requests occurred.

## Browser evidence pending

Playwright successfully reached `http://127.0.0.1:3100/`, but a new local
browser context requesting `/rom/25` was redirected to
`/login?next=/rom/25`. No authenticated session or credentials are available
to this agent, so the required ROM 25 Media -> Logos selection and the desktop,
mobile, and no-Hero measurements could not be performed without inventing
evidence. Existing selected media was not changed.

## Documentation

No architecture document changed. `CoverColumn` remains the owner of the
left-column logo and cover composition; its local responsibility comment now
records the non-overlap invariant.

## Deviations from Plan

None in production implementation. The authenticated browser evidence remains
open because the protected route requires a session unavailable to this agent.

## Self-Check: PASSED

- Production commit `db5f92e83` exists.
- The bounded logo lane, token gap, and unchanged cover child are present in
  `frontend/src/v2/components/GameDetails/CoverColumn.vue`.
