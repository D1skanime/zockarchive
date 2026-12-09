---
quick_id: 261209-hp2
job_id: 261209-ffff
status: complete
scope: phase-66-live-uat-fix
---

# Quick Task 261209-hp2 Summary

The Game Details Hero now starts directly after the fixed navigation, uses a
single stage/backdrop fade, and leaves the unbounded page artwork visible for
ROMs without an active Hero.

## Implementation

- Removed the duplicate detail-page navigation reservation so the Hero and
  no-Hero header begin at the navigation boundary.
- Kept the 170 px cover projection tied to the existing stage geometry and
  moved the tab row to the central 18 px layout token.
- Made the focused stage and its blurred full-width backdrop fade together at
  the side edges and from the configured lower fade point.
- Limited mobile Hero layout width to the available viewport and clipped only
  the mobile Hero container so its contrast field cannot increase document
  width.
- Disabled the bounded background-art layer when no Hero is visible, allowing
  the existing subdued page background to continue through the header instead
  of beginning at a hard lower-grid boundary.

## Abweichungen vom Zielbild

1. **Navigation gap:** corrected in implementation by removing the duplicate
   `--r-nav-h` page padding. Browser measurement is pending the orchestrator
   matrix.
2. **No-Hero hard strip:** corrected in implementation by keeping page art
   unbounded without an active Hero. Browser confirmation is pending.
3. **Stage seams:** corrected in implementation with a shared horizontal and
   lower-stage mask over the contained image and blurred backdrop. Browser
   confirmation is pending.
4. **1366 action/tab overlap:** corrected by restoring the Hero stage's true
   position below navigation; the existing 170 px projection and 28 px header
   action anchor retain their common stage boundary. Browser measurement is
   pending.
5. **390 px overflow and bands:** corrected in implementation with a bounded
   stage width and mobile clipping. Browser confirmation is pending.
6. **32 px tab offset:** corrected to the generated 18 px Hero-stage layout
   token. Browser measurement is pending.
7. **Diablo IV upper black strip:** remains unclassified. One local request to
   the already-running dev server for ROM 25 returned `401`, so the protected
   local medium could not be inspected without credentials. No retry, data
   change, or image alteration was made; the authenticated browser matrix must
   establish whether the strip is intrinsic to the selected source.

## Verification

- `npm run build:tokens` passed.
- `npm run typecheck` passed.
- `npm run build` passed, with pre-existing Lightning CSS `:deep` and bundle
  size warnings only.
- Targeted `trunk check` passed for all changed production and generated token
  files.
- No tests or test suites were created or run.
- The coordinating agent opened the already running local Vite page at
  `127.0.0.1:3100` and made one fixture-login attempt before the requested
  matrix. The stack reached the login form but neither authenticated the local
  fixture account nor reported a visible login error within the bounded wait.
  Therefore the protected game pages could not be measured without changing
  Dev credentials, data, or services. No such workaround was used, and the
  authenticated viewport matrix remains for the live Dev session.

## Documentation

No architecture document changed because this is a local layout correction:
component ownership, public APIs, permissions, persistence, and data flow are
unchanged.
