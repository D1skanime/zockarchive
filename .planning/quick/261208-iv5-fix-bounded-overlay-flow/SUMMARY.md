---
id: 261208-iv5
title: Fix bounded background overlay flow
status: complete
---

# Fix bounded background overlay flow

## Delivered

- Set the bounded shared overlay wrapper to `position: fixed`, matching the
  bounded artwork wrapper. It no longer consumes its calculated lower-area
  height in the shell's document flow.
- Marked the wrapper non-interactive so it cannot intercept the game header's
  action controls while the existing bounded mask, overlay, and A/B fade remain
  intact.
- Updated frontend architecture documentation for the shell-flow invariant.

## Verification

- `npm run typecheck` passed.
- `npm run build` passed, including service-worker generation. Existing legacy
  `:deep`, `vue3-pdf-app` eval, and chunk-size warnings remain unchanged.
- `git diff --check` passed. No tests or test suites were added or run before
  Live UAT.

## UAT boundary

The authenticated browser is Root-owned and unavailable to this Linux agent.
Root must verify `/rom/25?tab=overview` at 1789x1075: Hero near y124, lower
art near y404 with positive height, tabs directly after the 300px head, and
the More Actions menu remains clickable.
