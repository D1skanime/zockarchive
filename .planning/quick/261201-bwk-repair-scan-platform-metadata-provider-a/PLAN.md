---
quick_id: 261201-bwk
status: complete
---

# Repair Scan selector activation and selected-entry removal

## Scope

Repair the shared `ZASelect` behavior used by Scan platforms, metadata
providers, and scan type. The work keeps a single selector implementation and
does not alter scan requests, selection values, or menu data.

## Evidence and decisions

- `clearable` currently renders one trailing icon that calls `clear()`, which
  removes every local selection. It is not an item-specific removal action.
- Existing closable chips call `removeSelection(value)` with propagation
  stopped, but the wrapped chip layout presents rows as tightly packed inline
  tags and leaves the trailing clear icon visually ambiguous.
- The common activator already owns click and keyboard opening. The fix must
  make its full outlined field, not an inner adornment, the semantic control
  and must preserve separate stopped events for removal actions.
- Scan needs a readable generic selected-entry list, with one labelled remove
  action per entry and a separately labelled optional clear-all action. The
  shared primitive receives a narrow presentation mode rather than creating a
  second platform/provider selector.

## Tasks

1. Extend `ZASelect` with a reusable selected-entry list presentation and
   labelled clear-all behavior that preserves foreign values and per-item
   identity.
2. Apply it only to Scan platform and provider selectors, retaining their
   existing item/chip slots and counts.
3. Make the shared activator an actual full-area button-like control with
   correct focus, keyboard, pointer and stopped removal interactions; apply it
   to Scan type through the same primitive.
4. Update component and architecture documentation, run allowed static checks,
   complete an independent final review, and commit.

## Acceptance criteria

- Removing one selected platform or provider changes only that value.
- Clear-all, if present, is visibly labelled and cannot be confused with an
  item remove control.
- All selected names are readable as separated entries on desktop and mobile.
- Text, blank field area and chevron open every Scan selector. Removal and
  clear-all never open its menu.
- Keyboard and touch activation remain native; no nested buttons or parallel
  selector implementation are introduced.
- No browser automation, tests, scans, provider calls, or database mutation is
  run by the agent before human UAT.

## Implementation evidence

- The former trailing clear control emitted `clear`, bound to
  `selection.clear()`. It is distinct from the stopped per-item `remove`
  event and was therefore an ambiguous global action in the scan form.
- Scan now opts into the shared `selectedList` presentation and no longer
  enables `clearable` for platforms or providers. Each displayed entry owns
  exactly one stopped-propagation remove control.
- Scan type no longer has a decorative larger wrapper around a smaller field:
  its outlined 48px `ZASelect` field is itself the visible activator and focus
  target.
