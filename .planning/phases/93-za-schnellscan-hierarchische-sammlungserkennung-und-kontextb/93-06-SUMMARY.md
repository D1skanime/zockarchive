---
phase: 93
plan: "06"
subsystem: scanner-review-ui
tags: [folder-review, inventory, idempotency, storybook]
requires: ["93-05"]
provides: ["structural review composite", "mapping-bound review client"]
affects: ["93-07"]
tech-stack:
  added: []
  patterns: ["bounded continuation", "idempotent mutation", "explicit stale state"]
key-files:
  created: ["frontend/src/v2/components/Scan/FolderStructureReview.vue", "frontend/src/v2/components/Scan/FolderStructureReview.stories.ts", "frontend/src/v2/composables/useScanFolderReview.ts", "frontend/src/v2/data/scanFolderReview.ts"]
  modified: ["docs/FRONTEND_ARCHITECTURE.md", "frontend/src/v2/storybook/compositionInventory.ts"]
key-decisions:
  - "Pending review validation retains its original request and key until a final result."
  - "A stale response discards the snapshot and requires a fresh inventory."
completed: 2026-12-30
---

# Phase 93 Plan 06: Structural review component

The reusable review composite shows mapping-relative cases, their reasons and affected case scope, supports confirmed structural choices and revocation, and explicitly separates identity and region conflicts from the structural decision.

## Implementation

- The typed adapter calls the three protected inventory and decision routes. The composable owns mapping/revision scope, inventory continuation, case paging and mutation state. It repeats pending requests with the same key in bounded batches; the user can continue or cancel. A 409 discards stale evidence. Binding changes abort and clear the client state.
- Authorized users can choose collection, one game, later or revoke after confirmation. Read-only presentation has no decision controls. Incomplete counts are provisional; related cases are listed by available path or case identifier, with truncation disclosed. No shared primitive was modified.
- Story `Scan/Zusammengesetzt/FolderStructureReview` renders the real component in Normal, Empty, LongMany, Error and Pending states. German and English copy is provided; other locale files currently use English text.
- Architecture documentation records the component and its local-only capability. Plan 07 must connect mapping selection, permissions and events in the actual scan flow and provide the page story.

## Checks performed

- `NODE_OPTIONS=--max-old-space-size=4096 npm run typecheck`: passed before the final story metadata addition.
- Locale parity and sorted-key scripts passed; `git diff --check` passed. Targeted `trunk fmt` and `trunk check` passed for the component, story, adapter, composable and composition inventory. Commit hook checked all 24 changed files.
- No new tests, suite, browser, NAS, live provider, deployment or Dev scan ran. Runtime authorization, actual user flow and human accessibility/visual checks remain unverified.

## Deviations and limits

- The two tightly coupled tasks were committed together because the render-only component and its client contract were verified as one change. Wave report and shared state updates remain with the orchestrator. Affected cases outside the loaded page display their numeric case identifier rather than a path because the API supplies identifiers only.
- English text is used as a fallback in locales other than German and English. The client holds only the currently requested pages and does not export private paths. Cancellation cannot undo a request that the server has already completed; it clears the snapshot and requires a fresh inventory.

## Commit

`e04cac9f6` implements the component, client, story, locale keys and documentation.

## Self-Check: PASSED

The listed files and implementation commit exist. The orchestrator owns the wave counter, wave report and phase-state updates.
