---
title: Refresh metadata dialog gate repair
status: complete
---

# Refresh metadata dialog gate repair

## Outcome

`RefreshMetadataDialog` now consumes a dedicated typed composable for provider
preferences, scan orchestration, single-ROM media refreshes, and emitter
cleanup. Its scoped stylesheet is a focused sibling asset, keeping the dialog
SFC at 370 lines and the composable at 393 lines.

The media-refresh translator calls i18n without an interpolation argument when
there is no interpolation map, resolving the strict `vue-tsc` overload failure.
The visible dialog and scan request contract remain unchanged.

## Verification

- `npm run typecheck` passed.
- Focused `trunk check` passed for the changed frontend and documentation files.
- `git diff --check` passed.
- No tests, browser/UAT harness, provider request, database, NAS, Docker,
  Portainer, deployment, merge, push, or release action ran.
