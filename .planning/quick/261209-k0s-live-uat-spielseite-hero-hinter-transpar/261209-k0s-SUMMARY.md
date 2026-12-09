---
quick_id: 261209-k0s
job_id: 261209-ffff
status: complete
scope: game-details-hero-navigation-overlay
---

# Quick Task 261209-k0s Summary

Game Details Hero artwork now occupies the navigation reservation while the
detail navigation renders its controls as individual glass surfaces rather
than a full-width dark bar.

## Implementation

- Kept `AppLayout` unchanged. Only `.r-v2-det--with-hero` offsets the already
  reserved navigation height, so an active Hero stage begins at viewport top
  on desktop and mobile without changing Hero geometry, cover projection,
  action inset, or tab offset.
- Suppressed the detail-route navigation pseudo surface and its scrolled border
  only under the existing `.r-v2-nav-bar--detail` class. Other routes retain
  their navigation behavior.
- Applied the existing glass surface vocabulary to the detail-route brand link;
  the centre pill and user control retain their existing local glass styling.

## Measurements

The human completed authenticated Playwright measurement against
`127.0.0.1:3100` on commit `732522fab`. The desktop Hero values apply equally
to games 22, 24, and 25. Every Hero stage starts at viewport top, each visible
action row keeps its 28 px clearance, and tabs begin 18 px below the stage.

| Viewport | Hero stage | Button bottom | Tab top |
| --- | --- | --- | --- |
| 1366x768 | 0–346 | 318 | 364 |
| 1920x1080 | 0–486 | 458 | 504 |
| 2560x1440 | 0–648 | 620 | 666 |
| 3440x1440 | 0–648 | No visible action buttons | 666 |

For no-Hero game 1, the tab row begins at 413 px. At 390 px, every requested
game has `scrollWidth` 390 and the Hero stage runs from 0 to 200 px, so no
horizontal overflow returned.

## Verification

- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run build` passed. Existing build warnings concern legacy
  `:deep` selectors, a third-party `eval`, and bundle size.
- `trunk check frontend/src/v2/components/AppShell/AppNav.vue frontend/src/v2/views/gameDetails.css` passed.
- `git diff --check` passed.
- No tests or test suites were created or run.

## Documentation

No architecture document changed. The correction preserves component ownership,
public APIs, permissions, persistence, data flow, and the global AppLayout
navigation reservation.

## Deviations from Plan

None. The authenticated human measurement completed the outstanding check.

## Self-Check: PASSED

- The Quick Plan, Summary, and product commit `732522fab` exist.
- The authenticated measurement confirms the Hero origin, action clearance,
  tab spacing, and mobile width requirements.
