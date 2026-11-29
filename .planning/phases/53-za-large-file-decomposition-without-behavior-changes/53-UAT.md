# Phase 53 Human UAT

## Scope

Phase 53 is a behavior-preserving decomposition. No route, API, storage policy,
visible label, or intended product workflow was added or redesigned. Browser
comparison is human-owned under the job policy; this document records the
remaining live checks without claiming that they have been performed.

## Neu/geändert

These are internal ownership changes. Confirm that their existing user-facing
contracts remain reachable from the normal product surfaces.

1. Open an Edit ROM metadata surface that uses `ZAComboboxField`. Add a chip by
   typing text and pressing Enter or a comma, choose a suggestion by pointer and
   keyboard, remove one chip, clear the field, then save and reopen it.
   Expected: case-insensitive duplicate prevention, suggestions, focus,
   placement, labels and saved values match the prior behavior.
2. Open a settings or storage-management surface that uses `ZATable`. Sort each
   sortable column, activate a row, and inspect its empty and loading states if
   available.
   Expected: sort direction, row activation, named-cell content, responsive
   table/card presentation and entry animation match the prior behavior.
3. Exercise a mapped scan containing an archive and a PC title, then open any
   existing permitted download-manifest action for that title.
   Expected: archive discovery, catalog exclusion, PC component inventory,
   selected manifest members and download behavior retain their prior results;
   no source-library write or new permission prompt occurs.

## Nur umgestellt, muss aussehen wie vorher

The following checks compare unchanged appearance and interaction behavior.
They require a human browser comparison and are not passed by static evidence.

1. In both `v2-dark` and `v2-light`, compare `ZAComboboxField` at desktop and
   narrow widths. Check Floating UI placement, chips, suggestions, errors,
   disabled state, native attributes, focus rings and overflow.
2. Repeat the combobox interaction by mouse, touch, keyboard and gamepad.
   Verify delayed close, pointer handling, Escape, arrows, Enter, Backspace and
   focus restoration against the existing behavior.
3. Compare `ZATable` on desktop and narrow widths with sortable rows, custom
   header/cell slots, empty state and loading skeletons. Verify roles and
   keyboard activation remain unchanged.
4. Repeat an established archive scan and a selected folder-download flow using
   known test data. Verify failure handling, cancellation, cleanup, relative
   paths, mapping revision revalidation and read-only source policy are not
   visibly or operationally changed.

## Recording outcome

For every item, record the route or surface, test data identifier, theme and
input method, result, and any deviation. A mismatch is a regression candidate,
not evidence that this structural refactor changed an intended product contract.

## Current status

All items are pending human UAT. No browser, screenshot, Docker, runtime
instance, test, Storybook, Vitest or Pytest execution occurred for this plan.
