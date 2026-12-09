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

No tests, test suite, Docker resources, providers, database, migration, build,
merge, or push were run. The coordinating agent used the already running local
Vite page at `127.0.0.1:3100` for the requested browser check, but its local
fixture account was not accepted by the existing Dev stack. As a result, game
22 could not be opened in an authenticated browser session and the requested
arrow-key interaction could not be completed. No Dev data, credentials, or
services were changed to work around that environment limitation.

## Documentation

No architecture-document update was required. The new prop only controls the
existing local action-ribbon composition and adds no external data flow or
public API.
