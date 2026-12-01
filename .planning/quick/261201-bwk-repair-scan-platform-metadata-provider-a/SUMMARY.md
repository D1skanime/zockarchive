---
quick_id: 261201-bwk
status: complete
completed: 2026-12-01
---

# Scan selector activation and per-item removal

## Result

The Scan platform and metadata-provider fields now use the shared ZASelect
`selectedList` presentation. Every selected value is a separated, named row
with its own 40px remove control. The Scan form no longer enables the former
unlabelled trailing global-clear icon for these fields, so a visible X cannot
silently clear every local value. The existing selection helper still removes
only the matching value and preserves values owned by other provider groups.

The scan-type field no longer sits in a larger decorative wrapper: the outlined
48px ZASelect field is the complete visible and focusable activator. The shared
activator retains its full-field click and keyboard path. Nested clear/remove
controls stop pointer and keyboard propagation so using a removal control does
not open the menu.

## Evidence

- Static trace: trailing `clear` was bound to `selection.clear()`; item rows
  are bound to `removeSelection(item.value)`.
- `npm run typecheck` passed.
- Scoped `trunk fmt` and `trunk check` passed.
- `npm run build` passed. It retained existing unrelated warnings for legacy
  `:deep` syntax, a third-party PDF `eval`, and large chunks.
- Independent final review found and then verified the repair of a keyboard
  propagation blocker. No blocking findings remain.

No tests, browser automation, NAS scan, provider call, database mutation, or
runtime reset was performed before human UAT. The standing project rule assigns
browser verification to the human Dev environment.

## UAT handoff

- Select five platforms, remove one row, and confirm the other four, the count,
  and the scan payload remain unchanged; repeat for both provider groups.
- Click a field's text, empty area, and chevron; use keyboard open/close and
  remove with keyboard/gamepad. The remove control must not open the menu.
- Check platforms, providers, and Scan type on desktop and mobile after
  scrolling. The visible outlined scan-type field must be its full target and
  focus boundary.
- Reconfirm a single platform starts only that platform's scan; the previously
  fixed selected-owned cover behavior and intentionally suppressed media remain
  unchanged.

## Scope note

This quick repair does not complete the still-open Phase 54 large-file
decomposition work.
