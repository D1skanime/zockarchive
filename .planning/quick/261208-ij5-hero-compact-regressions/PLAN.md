---
id: 261208-ij5
title: Fix compact Hero layout regressions
status: in_progress
---

# Fix compact Hero layout regressions

## Scope

Repair only the two Root-UAT regressions introduced by the desktop Hero-height
change: keep the functional game head inside its 300px desktop footprint and
derive the bounded shared background from the lower-content boundary so it has
a non-zero area below the Hero.

## Steps

1. Compact the desktop cover column and header grid only while a Hero is
   visible, preserving the cover aspect ratio and all header actions.
2. Use the lower content boundary, including its intentional overlap, as the
   measured start for the existing shared A/B background renderer.
3. Run frontend typecheck and production build. Do not add or run tests before
   Live UAT. Record the authenticated-browser limitation for Root UAT.

## Acceptance criteria

- Desktop Hero media remains about 300 CSS pixels high; cover, title, and
  actions remain visible without overflowing into the tabs.
- The bounded background begins at the lower section's Hero overlap and has a
  positive viewport area, retaining the existing shared cross-fade.
- Mobile rules and no-Hero behavior remain untouched.
