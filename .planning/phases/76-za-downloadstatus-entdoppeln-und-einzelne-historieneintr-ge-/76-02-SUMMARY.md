---
phase: 76-za-downloadstatus-entdoppeln-und-einzelne-historieneintr-ge-
plan: "02"
status: complete
---

# Phase 76 Plan 02 Summary

The existing shared `DownloadOverview` remains the sole global and game-scoped
history projection. It no longer repeats an order-level state tag above the
per-file state, so a single-file handoff appears once and multi-file groups
retain their game grouping, file names, sizes and distinct file states. Each
non-active file has the existing localized removal label and a warning
confirmation. Successful removal resynchronizes canonical orders; active files
offer no removal action.

No new locale key or primitive was needed because the established removal text,
confirmation composite and `ZABtn` already match this bounded behavior.

Verification: frontend typecheck, focused Trunk check and production build
passed. No tests, browser automation or Storybook work ran before UAT.
