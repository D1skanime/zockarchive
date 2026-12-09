---
quick_id: 261209-he0
title: Remove hidden metric buttons from Hero header navigation
status: complete
completed: 2026-12-09
---

# Hidden Hero-header metric buttons removed from navigation

## Umsetzung

- Added the optional `showMetrics` prop to `GameActions`. Its default keeps the
  desktop metric menu group rendered for existing callers.
- The Hero header passes `showMetrics=false`, so its action ribbon no longer
  renders metric controls that the support column already owns.
- Removed the header-local CSS rule that previously hid rendered metric
  controls with `display: none`.

## Verifikation

- `trunk check frontend/src/v2/components/GameActions/GameActions.vue frontend/src/v2/components/GameDetails/GameHeader.vue`: passed.
- `cd frontend && npm run typecheck`: passed.
- `git diff --check`: passed.

No tests, test suite, browser, Docker resources, providers, database,
migration, build, merge, or push were run. The requested browser interaction
is delegated to the coordinating agent, which may use an already running local
development environment without starting a harness.

## Documentation

No architecture-document update was required. The new prop only controls the
existing local action-ribbon composition and adds no external data flow or
public API.
