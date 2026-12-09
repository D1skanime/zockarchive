---
quick_id: 261209-gtm-phase-66-review-gamepad-steuerung-f-r-he
title: Restore gamepad editing for Hero focus coordinates
status: in_progress
created: 2026-12-09
scope: phase-66-review-cr-02
depends_on:
  - 261209-gk0-phase-66-review-detail-scroll-owner-und
---

# Restore gamepad editing for Hero focus coordinates

1. Route slider-originated coordinate changes through the existing clamped
   focus mutation so keyboard, pointer, and controller changes share one
   state path.
2. Subscribe the focused Hero coordinate sliders to the established
   `gamepad:buttondown` signal. D-pad left/right changes the focused axis by
   its native one-percent step, without relying on synthetic keyboard default
   behavior.
3. Run the permitted frontend typecheck, record the result, and update the
   quick-task entry in planning state. No tests, browser, Docker, provider,
   database, migration, or full suite are in scope.

## Documentation impact

No architecture-document update is needed. This is a view-local use of the
existing universal gamepad event and does not add a public input contract.
