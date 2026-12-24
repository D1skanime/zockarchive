---
title: Repair RefreshMetadataDialog typecheck and file-size gate
type: quick
status: in_progress
---

# Refresh metadata dialog gate repair

## Scope

Repair the new `vue-tsc` overload failure without changing scan behavior, and
split the oversized dialog along its stable UI-state boundary. The extracted
composable remains the sole owner of scan configuration, provider persistence,
operation lifecycle, and cleanup. The SFC retains the dialog presentation.

## Steps

1. Move refresh-dialog state and scan orchestration into a typed v2 composable,
   including the existing media-refresh integration and emitter cleanup.
2. Keep the dialog markup as the consumer of that state, move its scoped styles
   to an external sibling stylesheet, and use a conditional i18n call so an
   omitted interpolation map never reaches the strict overload.
3. Run only the affected frontend typecheck and focused formatting/static checks,
   inspect the diff and line counts, update `STATE.md`, write the summary, and
   commit the repair.

## Acceptance criteria

- `RefreshMetadataDialog.vue` is within the 450-line gate and its state is not
  duplicated.
- The i18n callback accepts absent interpolation values under strict TypeScript.
- No test suite or browser/UAT harness is run before live acceptance.
