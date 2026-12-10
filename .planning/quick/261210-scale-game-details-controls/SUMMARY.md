---
id: 261210-scale-game-details-controls
status: complete
completed: 2026-12-10
source: Phase 67 verification gap
---

# Scale Game Details control chrome

## Result

The existing Game Details `--r-det-scale` now reaches the header, action
ribbon, tab rail, and previous/next controls. Reusable action and tab
components retain an inherited scale fallback of `1`, so the change does not
alter their use outside the Game Details page.

## Changes

- Added page-local aliases for header spacing, typography, and tab geometry.
- Scaled the header title, metadata, platform and verified icons, action ribbon
  spacing, action-button geometry, tab labels and padding, and neighbour
  buttons from the same central source.
- Kept logo geometry CSS-owned. No JavaScript layout measurement was added.

## Verification

- `cd frontend && npm run typecheck` passed.
- Scoped `trunk check` on the seven modified frontend files passed.
- `cd frontend && npm run build` passed. Existing legacy `:deep`, third-party
  direct-eval, and chunk-size warnings remain unrelated.
- No tests, browser tooling, Docker, provider, database, or library-data
  operation was performed before UAT.

## Documentation

No architecture-document update was needed: the existing Phase 67 ownership
description already identifies Game Details as the owner of its local scale
tier, and this quick fix only completes that documented propagation.
