---
quick_id: 261219-3o8
status: complete
job_id: 261218-2915
---

# Nach Freigabe: gezielte Download- und Handbuchtests

## Result

- Backend endpoint coverage now exercises the real catalog-manual lifecycle:
  assign with the exact route arguments, serve the manually assigned PDF
  inline, remove by persisting `unassigned`, keep the source file present,
  and reject an unprepared source member with the safe 404 detail.
- Frontend transport coverage verifies that both `manual` and explicit
  `null` category values reach the existing endpoint unchanged.
- FilesTab navigation coverage calls the composable handlers directly and
  verifies the explicit `unassigned` projection, reassignment request,
  refresh, and retry-safe error state.
- Prepared download selection coverage calls dialog-local handlers directly:
  only ready members enter a group selection, individual deselection remains
  independent, the start payload is bounded, and preparation-only selection
  cannot start.
- The pre-existing API test now reads `uploadManual` from the public default
  API facade instead of a non-exported named symbol; its existing assertions
  are unchanged.

## Verification

- `npm run test -- src/services/api/rom.test.ts
  src/v2/components/GameDetails/FilesTab/useFilesTabNavigation.test.ts
  src/v2/components/GameDetails/DownloadSelectionDialog.logic.test.ts`:
  3 files, 10 tests passed.
- Isolated Phase34 PostgreSQL run for
  `backend/tests/endpoints/roms/test_files.py -q`: 26 tests passed, 7
  pre-existing skips.
- `npm run typecheck`, focused Trunk checks, and whitespace check passed.

No click/mouse simulation, render snapshots, browser tests, or full test suites
were added or run.
