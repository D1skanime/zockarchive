---
quick_id: 261209-kek
status: incomplete
completed: 2026-12-09
commits:
  - 630952dbf
---

# Game logo and cover column

The active owned logo is now coordinated once by `GameHeroHead` and rendered
above the fixed-width cover in the top-anchored desktop column. The metadata
header retains its semantic text title only when no usable logo is available.

## Implementation

- Kept the explicit bounded Hero grid row that prevents the header from
  overflowing the Hero stage.
- Removed only the projected cover transform and its obsolete lower support
  reservation, leaving the action ribbon stage-end aligned.
- Made an image load failure clear the coordinated logo source, restoring the
  right-column text title without duplicate branding.
- Retained the centred stacked mobile flow and its existing cover sizing.

## Verification

- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run build` passed. Existing third-party CSS and bundle
  size warnings were emitted unchanged.
- Targeted `trunk check` passed for the five changed Vue/CSS files.
- `git diff --check` passed.
- A direct Playwright visit to `http://127.0.0.1:3100/rom/24` redirected the
  unauthenticated browser to `/login?next=/rom/24` (HTTP 200 login page).
  No authenticated session or credentials were available, so the required
  protected-page measurements were not asserted.

## Browser measurements

Not available. The local browser reached the login redirect above but could
not read games 1, 22, 24, or 25 without an authenticated session. No data,
credentials, services, or external providers were modified.

## Decisions

- The left column uses the same navigation-control plus `--r-space-6` anchor
  for Hero and no-Hero desktop layouts, so switching artwork does not move the
  logo or cover vertically.
- The owned-logo state belongs to `GameHeroHead`, which coordinates the cover
  slot and right-header fallback from one source.

## Deviations from Plan

- Preserved `grid-template-rows: minmax(0, 100%)` despite the plan wording
  about removing a grid-row workaround. It is the previously verified guard
  against the Hero header overflow; only the cover projection and lower
  reservation were removed.

## Self-Check: INCOMPLETE

- Production commit `630952dbf` exists.
- All five changed production files and this summary exist.
- The required authenticated logo, cover, action, and overflow measurements
  remain unavailable because the isolated browser redirects to the Dev-App
  login page.
