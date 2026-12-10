---
id: 261210-scale-game-details-controls
status: in_progress
created: 2026-12-10
source: Phase 67 verification gap
---

# Scale Game Details control chrome

## Objective

Extend Phase 67's existing page-local `--r-det-scale` to the Game Details
header, action ribbon, tab rail, and previous/next controls. The scale remains
neutral outside the Game Details page and logo sizing stays CSS-only.

## Scope

1. Add page-local aliases for header, tabs, and neighbour controls.
2. Let the affected reusable controls consume inherited scale variables with a
   default of `1`, so other routes retain their current geometry.
3. Run only frontend typecheck, scoped Trunk, and production build. Do not run
   tests, browser tooling, Docker, providers, or data operations before UAT.

## Acceptance criteria

- The complete Game Details header and action ribbon scales from the one
  `--r-det-scale` source at qualified large tiers.
- Tab dimensions and previous/next control dimensions scale from that source.
- No JavaScript logo measurement is added.
- Static checks pass and the quick task records the actual evidence.
