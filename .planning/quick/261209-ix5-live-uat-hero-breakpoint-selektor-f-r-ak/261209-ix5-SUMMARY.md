---
quick_id: 261209-ix5
job_id: 261209-ffff
status: complete
scope: hero-action-breakpoint-selector
---

# Quick Task 261209-ix5 Summary

The desktop Hero compaction now targets the emitted V2 breakpoint token, so the
stage-relative logo cap and action-row spacing apply at every requested desktop
width.

## Implementation

- Replaced the unreachable `html[data-bp~="lg"]` selector in all three related
  Hero compactness rules with `html[data-bp~="md-and-up"]`.
- Kept the existing stage-relative logo cap, compact header spacing, and zero
  action-row block margins unchanged. No Hero geometry, cover projection, tab
  offset, mobile rule, data, or permission behavior changed.

## Breakpoint Evidence

- `useBreakpoint` emits `md-and-up` from 960 px upward. It therefore applies
  at 1366 px, 1920 px, and 2560 px, and never applies while `sm-and-down` is
  active below 960 px.
- The previous `lg` token is not emitted. At 1366 px the known attribute value
  contains `sm-and-up md-and-up lg-and-up lg-and-down`, so the new selector
  reaches the compact rules that the previous selector skipped.

## Abweichungen vom Zielbild

1. **Authenticated live measurements:** a direct local Playwright attempt
   reached the unauthenticated application but did not expose `data-bp` or a
   protected game page, so it cannot supply authentic button, stage, and tab
   rectangles. The source proof is concrete: `md-and-up` uses
   `(min-width: 960px)` and is emitted into `data-bp`; it therefore matches
   1366, 1920, and 2560 px while excluding `sm-and-down`. Live-UAT must still
   confirm at 1366x768, 1920x1080, and 2560x1440 that
   `buttonBottom <= stageBottom - 28`.

## Verification

- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run build` passed. Existing warnings concern legacy
  `:deep` selectors, a third-party `eval`, and bundle size.
- `trunk check frontend/src/v2/components/GameDetails/GameHeader.vue` passed.
- `git diff --check` passed.
- No tests or test suites were created or run.

## Documentation

No architecture document changed. This CSS selector correction does not alter
component ownership, public APIs, permissions, persistence, or data flow.

## Deviations from Plan

None, the plan was executed exactly as written.

## Self-Check: PASSED

- The Quick Plan, Summary, product commit, and state entry exist.
