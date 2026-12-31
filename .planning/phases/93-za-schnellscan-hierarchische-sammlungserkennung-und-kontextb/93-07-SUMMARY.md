---
phase: 93
plan: "07"
subsystem: scanner-ui
tags: [inventory, review, quick-scan, storybook]
requires: ["93-06"]
provides: ["mapping-bound scan review interface", "inventory snapshot scan request"]
affects: ["scan view", "operation admission"]
key-files:
  created: ["frontend/src/v2/components/Scan/ScanFolderPanel.vue", "frontend/src/v2/views/Scan.stories.ts", "93-UAT-HANDOFF.md"]
  modified: ["frontend/src/v2/data/operations.ts", "frontend/src/v2/composables/useScanView/index.ts", "docs/FRONTEND_ARCHITECTURE.md"]
key-decisions:
  - "The selected scope carries the exact reviewed inventory run and generation into quick-scan admission."
  - "A stale admission requires a deliberate inventory refresh without clearing the selected path."
completed: 2026-12-30
---

# Phase 93 Plan 07: Scan integration and handoff

Commit `80d485041` connects the protected Scan page to mapping-bound folder review, structural choices, candidate preview and quick scan. Selecting one mapped platform exposes a relative scope field. The preview pages candidates using the same run and generation, retaining up to 100 previous page cursors. A selection is entered as a relative path and inventoried before scanning. Pending decisions retain their original idempotency key; a stale scan or inventory requires explicit refresh. The existing PC collection-promotion request remains distinct. Generated operation types now include the backend-owned snapshot field.

The actual Scan view, scan content and folder panel have stories with synthetic, locally intercepted requests. The human must inspect those stories and the real Dev flow; no browser or Storybook was opened. Architecture and UAT handoff describe the boundaries and follow-ups. No tests, suite, provider, NAS, Dev scan, deployment or release were run.

## Checks

- Frontend typecheck and production build passed with `NODE_OPTIONS=--max-old-space-size=4096`; build emitted existing CSS and dependency warnings.
- Targeted Trunk checks and commit hook passed; locale parity and sorting passed; Python handler/model/endpoint compilation and staged whitespace checks passed.
- Actual browser behavior, protected legacy conflicts, scan admission on real Dev, paging under concurrent source changes and human acceptance remain unverified. Backend Wave 1–5 evidence is recorded in the corresponding wave reports and was not rerun.

## Limitations and deviations

- Page stories use synthetic API fixtures, but no browser execution verifies their visual or interactive state. The long/many ScanViewContent story was corrected in Quick 261230-rc8 to use 32 long synthetic platform names; the folder panel fixture supplies multiple candidate pages.
- Candidate selection is typed as a mapping-relative path rather than clicked from the preview. The client retains at most 100 backward cursors; forward pagination has no such page limit.
- English fallback copy is used outside German and English locales. Existing incomplete or changed inventory and protected entry behavior require real Dev confirmation. Large-scale performance and reversible legacy correction are separate follow-ups.
- The two planned tasks were committed together because implementation, stories and domain documentation form one coherent integration. The orchestrator owns the Wave 6 story count, wave report and shared state updates.

## Self-Check: PASSED

The named core files and commit `80d485041` exist; the UAT handoff is included in that commit.
