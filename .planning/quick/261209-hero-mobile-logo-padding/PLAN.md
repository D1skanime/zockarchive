---
quick_id: 261209-hero-mobile-logo-padding
type: execute
wave: 1
depends_on: []
files_modified:
  - frontend/src/v2/components/GameDetails/GameHeroHead.vue
  - .planning/quick/261209-hero-mobile-logo-padding/SUMMARY.md
  - .planning/STATE.md
autonomous: true
---

# Quick Task Plan: Restore the mobile Hero logo lane

## Scope

The desktop-only Hero logo navigation offset currently has no breakpoint guard.
At `sm-and-down` it overrides the smaller stacked-header top padding, pushing
the logo and cover below the Hero fade. Restrict the offset to `md-and-up` so
the existing mobile rule again owns the padding.

## Steps

1. Add the established `html[data-bp~="md-and-up"]` guard to the desktop
   Hero-with-logo content-padding selector. Do not change tokens, Hero height,
   logo dimensions, cover geometry, media data, or any unrelated navigation.
2. Verify the selector cascade statically: the desktop offset applies at
   `md-and-up`, while the existing `sm-and-down` stacked padding retains
   precedence on mobile. Run typecheck, production build, scoped Trunk and
   whitespace checks only. No tests or browser harness are authorized before
   renewed Live-UAT.
3. Record the exact correction and the browser-verification limitation in the
   Quick Summary and STATE, then make one atomic commit.

## Acceptance

- Hero-with-logo mobile content uses `var(--r-space-2)` top padding.
- Desktop retains the navigation-aware logo lane.
- Only the intended production selector plus GSD artifacts change.
