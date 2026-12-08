---
id: 261208-ip8
title: Fix live Hero geometry regressions
status: complete
---

# Fix live Hero geometry regressions

## Delivered

- Moved the nested game-head grid, compact Hero dimensions, and mobile grid
  rule into `GameHeroHead`, the component that owns those DOM descendants.
  The desktop cover and functional header now occupy columns rather than a
  vertically stacked block behind the tabs.
- Added a short layout-settling measurement to the route-owned background
  boundary. It retains only in-viewport lower-section coordinates, so a
  provisional boundary below the viewport cannot collapse the bounded A/B
  renderer to zero height.
- Updated the frontend architecture documentation for both ownership and
  layout-stability contracts.

## Verification

- `npm run typecheck` passed.
- `npm run build` passed, including service-worker generation. Existing legacy
  `:deep`, `vue3-pdf-app` eval, and chunk-size warnings remain unchanged.
- `git diff --check` passed. The built GameDetails stylesheet contains scoped
  game-head-content selectors owned by `GameHeroHead`.
- No tests or test suites were added or run before Live UAT.

## UAT boundary

The authenticated browser session remains Root-owned and unavailable to this
Linux agent. Root must remeasure `/rom/25?tab=overview` at 1789x1075: head
content must be at most the 300px Hero height, and the bounded background must
start at the lower Hero overlap with positive height through the viewport.
