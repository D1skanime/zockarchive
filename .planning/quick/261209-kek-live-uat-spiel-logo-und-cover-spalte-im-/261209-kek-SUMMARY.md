---
quick_id: 261209-kek
status: complete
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
- Human authenticated Playwright verification completed the required protected
  route measurements and visual inspection on commit `630952dbf`.

## Browser measurements

The human measured games 1, 22, 24, and 25 while authenticated. The left
column begins at y=128 in every requested desktop width, for Hero and no-Hero
games alike. Mobile `scrollWidth` is 390 for every requested game, with no
horizontal overflow.

| Viewport | Hero stage bottom | Button bottom | Tab top |
| --- | --- | --- | --- |
| 1366x768 | 346 | 318 | 364 |
| 1920x1080 | 486 | 458 | 504 |
| 2560x1440 | 648 | 620 | 666 |

The Hero measurements apply equally to games 22, 24, and 25. For no-Hero game
1, the action-button bottom is 363 and the tab row begins at 413. The visual
inspection confirmed that logo, cover, and actions do not overlap.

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

## Self-Check: PASSED

- Production commit `630952dbf` exists.
- All five changed production files and this summary exist.
- The authenticated measurement confirms the stable left-column anchor, action
  clearance, tab spacing, and mobile-width requirements.
