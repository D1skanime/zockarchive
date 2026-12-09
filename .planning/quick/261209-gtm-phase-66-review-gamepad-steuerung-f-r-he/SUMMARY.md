---
quick_id: 261209-gtm-phase-66-review-gamepad-steuerung-f-r-he
title: Restore gamepad editing for Hero focus coordinates
status: complete
completed: 2026-12-09
---

# Gamepad Hero focus coordinate editing restored

## Umsetzung

- Routed both Hero focus sliders through the shared clamped coordinate mutation.
- Added a focused-slider listener for the established `gamepad:buttondown`
  event. D-pad left and right now change the focused X or Y coordinate by one
  percent without depending on synthetic keyboard default actions.
- Pointer editing, keyboard range input, explicit Save, and Reset retain their
  existing behavior and persistence path.

## Verifikation

- `git diff --check`: passed.
- `cd frontend && npm run typecheck`: passed.

No tests, Stories, browser, Docker, provider, database, migration, or full
suite were run.

## Documentation

No architecture-document update was required. The view consumes the existing
universal gamepad event and adds no public input contract or data flow.
