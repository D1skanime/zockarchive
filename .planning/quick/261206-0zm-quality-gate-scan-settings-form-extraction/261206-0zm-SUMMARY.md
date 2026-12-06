---
quick_id: 261206-0zm
title: Extract Scan Settings form below the source-file limit
status: complete
completed: 2026-12-06
---

# Quick 261206-0zm Summary

Quality Gate Round 1 found `ScanSettings.vue` at 709 lines, above the 450-line
limit. The route now keeps its configuration lifecycle, persistence,
permissions, dirty state, and leave protection, while the cohesive editable
form presentation is owned by a Settings feature composite.

## Changes

- Added `ScanSettingsForm.vue` for the existing priority, media, and export
  controls, including their current items, translations, conditions, and
  responsive form styles.
- Added the focused shared `ScanForm` type so the parent keeps the single
  mutable form object and the component receives it without a second store or
  persistence path.
- Kept the existing sticky save bar, including its narrow-screen BottomNav and
  safe-area offset, in the route that owns saving and reset actions.
- Documented the Settings ownership boundary in `FRONTEND_ARCHITECTURE.md`.

## Verification

- `ScanSettings.vue`: 311 lines.
- `ScanSettingsForm.vue`: 379 lines.
- `git diff --check`: passed.
- Scoped `trunk fmt` and `trunk check`: passed.
- `frontend npm run typecheck`: passed.

No tests, browser automation, services, Docker resources, provider requests,
or Dev data mutation were run. Live UAT remains the existing human-owned Scan
Settings retest at narrow and desktop widths.
