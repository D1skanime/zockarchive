---
id: 261208-ij5
title: Fix compact Hero layout regressions
status: complete
---

# Fix compact Hero layout regressions

## Delivered

- Kept the renderable desktop Hero at 300px while compacting the Hero-only
  cover column and header grid so the complete cover, title, and actions stay
  within the game head instead of being clipped by it.
- Moved the shared background boundary measurement to the lower details
  section. Its established 20px Hero overlap now anchors the bounded A/B
  renderer, leaving a positive area below the Hero without re-enabling the
  global blue fallback.
- Updated the frontend architecture description for the lower-section anchor.

## Verification

- `npm run typecheck` passed.
- `npm run build` passed on the second allowed attempt. The first attempt
  reached bundle generation but failed in the existing PWA service-worker cache
  step; the retry generated the service worker successfully. Existing warnings
  from legacy `:deep` syntax, `vue3-pdf-app` direct eval, and chunk size remain.
- `git diff --check` passed. No tests or test suites were added or run before
  Live UAT.

## UAT boundary

The authenticated browser belongs to Root's existing user session and is not
available to this Linux agent. Root must verify `/rom/25?tab=overview` at the
reported desktop viewport: all head controls visible, a non-zero dimmed
background area beginning at the lower Hero edge, and unchanged mobile/no-Hero
behavior.
