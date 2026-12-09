---
quick_id: 261209-im7
job_id: 261209-ffff
status: complete
scope: hero-action-bottom-clearance-and-no-hero-background
---

# Quick Task 261209-im7 Summary

The compact desktop Hero header now derives its logo limit from the measured
stage, and the detail page removes the Hero-only left contrast ramp whenever
no Hero is active.

## Implementation

- Compacted only the `lg` Hero header and capped its active logo at ten percent
  of the measured Hero stage. This keeps the visible action row within the
  existing 28 px stage clearance without changing the 170 px cover projection,
  the tab offset, or wider desktop and mobile layouts.
- Removed the left-to-right artwork contrast ramp from no-Hero Game Details.
  The existing vertical contrast fade remains, so the selected page art stays
  readable without forming a distinct dark cover column.

## Abweichungen vom Zielbild

1. **Visible action bottom at 1366x768:** the layout cause is corrected by
   reducing the `lg` Hero logo relative to the actual stage rather than its
   header container. Static checks passed. A direct local browser attempt
   against `127.0.0.1:3100` reached the login form, but the available
   isolated account did not establish an authenticated session. The requested
   authenticated `getBoundingClientRect()` measurements at 1366x768,
   1920x1080, and 2560x1440 therefore remain for Live-UAT; no credentials,
   service, or library data were changed to bypass that boundary.
2. **Kirby no-Hero left column:** the global artwork overlay was the remaining
   source of the left-side contrast ramp. It now uses the existing vertical
   detail fade without the horizontal ramp when the rendered details page has
   no Hero. The requested 1920 px visual confirmation likewise remains for
   Live-UAT because the local browser session could not authenticate.

## Verification

- `git diff --check` passed.
- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run build` passed. Existing warnings concern legacy
  `:deep` selectors, a third-party `eval`, and bundle size.
- `trunk check frontend/src/v2/components/GameDetails/GameHeader.vue frontend/src/v2/styles/global.css` passed.
- No tests or test suites were created or run.
- A direct browser check against the existing local Dev session reached the
  login page but could not create an authenticated session with the available
  isolated account. No browser harness or service was created, and no
  credentials, data, or providers were altered or contacted.

## Documentation

No architecture document changed. This correction keeps component ownership,
public APIs, permissions, persistence, and data flow unchanged.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Corrected the actual no-Hero contrast owner**
- **Found during:** Task 2
- **Issue:** The hard left column originated in the shared artwork overlay, not
  the local detail stylesheet.
- **Fix:** Scoped the overlay's existing vertical fade to no-Hero details and
  removed only its horizontal Hero contrast ramp.
- **Files modified:** `frontend/src/v2/styles/global.css`
- **Commit:** `f9c0fd761`

## Self-Check: PASSED

- The Quick Plan, Summary, and both product commits exist.
