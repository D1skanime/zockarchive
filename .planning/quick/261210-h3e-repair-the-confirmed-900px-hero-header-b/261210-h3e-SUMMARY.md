---
quick_id: 261210-h3e
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
title: Repair the confirmed 900px Hero header blend overflow
status: complete
completed: 2026-12-10
---

# Repair the confirmed 900px Hero header blend overflow

## Result

`GameHeader` now derives the Hero header contrast field's tablet right extension
from the existing responsive `--r-row-pad` token. The field therefore ends at
the page edge instead of assuming a 32px remainder at the 900px breakpoint.
The left blend, markup, stacking rules, action controls, and tab behavior are
unchanged; no JavaScript geometry or global overflow clipping was introduced.

## Evidence

The focused headless-browser CSS-DOM probe used the production selectors and
the actual component CSS. It measured the document width contract below:

| Viewport width | `clientWidth` | `scrollWidth` | right blend extension |
| --- | ---: | ---: | --- |
| 899px | 899px | 899px | -72px (stacked path) |
| 900px | 900px | 900px | -20px |
| 901px | 901px | 901px | -20px |
| 1024px | 1024px | 1024px | -36px |
| 1199px | 1199px | 1199px | -36px |
| 1200px | 1200px | 1200px | -36px |

At 900px and 901px the 20px extension is exactly the responsive page gutter;
at the wider tablet widths the normal 36px gutter applies. The 899px stacked
path retains its pre-existing clipped Hero composition and has no document
overflow.

`npm run typecheck`, scoped `trunk check` for `GameHeader.vue`, `npm run build`,
and `git diff --check` passed. No tests or test suites were added, edited, or
run.

## UAT boundary

The local browser route redirects to login and has no authenticated library
session, so actual ROM 25 tab/action clicks cannot be truthfully reproduced in
this checkout. The measured DOM fixture validates the CSS geometry only. The
next authenticated UAT should click all eight ROM 25 Hero tabs at 899, 900,
901, 1024, 1199, and 1200px and confirm `scrollWidth === clientWidth` while
the soft blend remains visible.

## Documentation

The local component comment now documents the responsive-gutter invariant.
No architecture document changes are needed: the correction consumes the
already documented global layout token without altering component ownership or
workflow.
