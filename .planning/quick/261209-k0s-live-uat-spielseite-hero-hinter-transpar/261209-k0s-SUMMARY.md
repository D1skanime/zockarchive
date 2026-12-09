---
quick_id: 261209-k0s
job_id: 261209-ffff
status: incomplete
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

The direct Playwright attempt used `frontend/node_modules/playwright` against
the running local application at `127.0.0.1:3100`. It reached the existing
login form, but the available isolated account did not create an authenticated
session (`BROWSER_AUTH_BLOCKED`). The requested protected ROM measurements and
desktop/mobile interactions could therefore not be recorded. No credentials,
services, media, library data, providers, or browser harnesses were changed.

| Requested evidence | Result |
| --- | --- |
| Hero stage top, action clearance, and tab offset for games 22/24/25 | Not available without an authenticated local session |
| No-Hero navigation-control to Cover distance for game 1 | Not available without an authenticated local session |
| 390 px `scrollWidth` and control interaction | Not available without an authenticated local session |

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

None. The browser limitation is recorded above rather than represented as a
measurement.

## Self-Check: INCOMPLETE

- The Quick Plan, Summary, and product commit `732522fab` exist.
- The required authenticated route measurements remain unavailable because the
  existing isolated login receives HTTP 403 from the Dev-App endpoint.
