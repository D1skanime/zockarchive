---
id: 261208-ip8
title: Fix live Hero geometry regressions
status: in_progress
---

# Fix live Hero geometry regressions

## Scope

Repair the two Root-measured desktop regressions only. Place game-head layout
rules in the component that owns the nested DOM so the compact Hero uses its
desktop grid, and make the shared background boundary wait for a stable,
in-viewport lower-section coordinate.

## Steps

1. Move the game-head grid and compact Hero rules from the parent scoped style
   into `GameHeroHead`, preserving the existing mobile override.
2. Stabilize the measured lower-section boundary across the initial layout and
   font/image reflow, while never storing an off-viewport boundary.
3. Run frontend typecheck/build and record the Root-only authenticated-browser
   UAT limitation. Do not add or run tests before Live UAT.

## Acceptance criteria

- At desktop width, cover and header render in columns inside the 300px Hero
  head instead of stacking and clipping.
- A bounded background starts at the lower Hero edge with positive viewport
  height, preserving the existing A/B opacity transition and no blue fallback.
- Mobile and no-Hero styles are unaffected.
