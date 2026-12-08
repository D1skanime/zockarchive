---
id: 261208-kzs
title: Add accepted PDF and background logic tests
status: complete
date: 2026-12-08
---

# Add accepted PDF and background logic tests

## Implementation

- Added direct composable coverage for delayed PDF.js readiness, event-bus
  binding and cleanup, plus focused gamepad zoom routing and disabled controls.
- Added direct provider-level coverage for the A/B background lifecycle: the
  active layer remains visible until image decode completes, then the inactive
  prepared layer becomes active.
- Updated the existing background tests to read the accepted extracted
  `useGameDetailsBackground` owner instead of the former view-local location.

## Verification

- `npx vitest run src/v2/composables/usePdfDocumentControls/index.test.ts src/v2/layouts/AppLayout.test.ts src/v2/views/GameDetails.test.ts`: 16 passed.
- `npm run typecheck`: passed.
- `git diff --check`: passed.
- No product code changed and no complete suite ran.
