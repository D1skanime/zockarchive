---
id: 261128-r3k
title: Repair Gate07 locale contracts and frontend test seams
status: complete
job_id: 261127-4490
files_modified:
  - frontend/src/locales/*/rom.json
  - frontend/src/v2/config/__tests__/media-locales.baseline.json
  - frontend/src/v2/config/project-locales.baseline.json
  - frontend/src/v2/config/project-locales.test.ts
  - frontend/src/v2/components/Dialogs/DeleteRomDialog.test.ts
  - frontend/src/v2/components/Dialogs/MatchRomDialog.test.ts
  - frontend/src/v2/components/GameDetails/DownloadAccessibility.test.ts
---

# Quick Plan: Gate07 locale contracts and test seams

## Objective

Repair the deterministic Gate07 frontend failures without weakening their
contracts. Update all approved localized download feedback, regenerate the
corresponding approved locale digests, and bind component tests to the current
callback and server-acknowledged contracts.

## Tasks

1. Compare the 18-locale semantic changes with the approved scoped download
   feedback, translate the three new phase-specific errors, and sort all ROM
   locale files with the repository validator.
2. Update the approved locale baselines and the stale dialog/download test
   seams: the extracted classic-match callback, server-side exclusion request
   envelope and acknowledgement, and visible selected component inventory.
3. Run only the eight affected Vitest files, frontend typecheck, both locale
   validators, and scoped Trunk checks. Inventory only the current job's Phase
   34 resource names before any cleanup; do not alter foreign resources.
