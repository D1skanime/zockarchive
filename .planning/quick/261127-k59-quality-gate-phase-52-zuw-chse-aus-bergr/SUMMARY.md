---
quick_task: 261127-k59
title: Restore Phase 52 changed-file line baselines through coherent extractions
status: complete
completed: 2026-11-27
job_id: 261127-4490
baseline: 5227108ff01cb208b22b1bf1c1ee49e2cf633a38
task_commits:
  - bf2a097e7
  - c60cc8b8d
  - 67c4ec75f
  - 927e397cd
  - e24aca324
  - a6a4bb62f
  - 9c6eddf78
---

# Quick Task 261127-k59: Restore Phase 52 Changed-File Line Baselines

The Phase 52 growth was returned to its pre-phase physical line baselines by
moving cohesive behavior into focused owners, without changing public routes,
contracts, authorization, scan lifecycle, or download policy.

## Final Line-Count Gate

Counts use `git show 5227108ff01cb208b22b1bf1c1ee49e2cf633a38:<path> | wc -l`
for the baseline and `wc -l` for the current file.

| File | Baseline | Final | Result |
| --- | ---: | ---: | --- |
| `backend/endpoints/download_manifests.py` | 399 | 399 | Pass |
| `backend/endpoints/responses/download_manifest.py` | 78 | 69 | Pass |
| `backend/endpoints/responses/rom.py` | 1,180 | 1,142 | Pass |
| `backend/endpoints/roms/__init__.py` | 2,307 | 2,219 | Pass |
| `backend/handler/database/catalog_lifecycle_handler.py` | 450 | 450 | Pass |
| `backend/handler/database/download_manifests_handler.py` | 446 | 427 | Pass |
| `backend/handler/database/roms_handler.py` | 4,817 | 4,816 | Pass |
| `backend/handler/filesystem/roms_handler.py` | 1,306 | 1,302 | Pass |
| `backend/handler/metadata/igdb_handler.py` | 1,523 | 1,523 | Pass |
| `backend/handler/metadata/moby_handler.py` | 1,394 | 1,394 | Pass |
| `backend/handler/metadata/ss_handler.py` | 1,310 | 1,310 | Pass |
| `frontend/src/services/api/rom.ts` | 1,050 | 1,040 | Pass |
| `frontend/src/v2/components/Dialogs/DeleteRomDialog.vue` | 301 | 234 | Pass |
| `frontend/src/v2/components/Dialogs/MatchRomDialog.vue` | 760 | 759 | Pass |
| `frontend/src/v2/components/GameDetails/DownloadSelectionDialog.vue` | 331 | 319 | Pass |
| `frontend/src/v2/components/Scan/ScanViewContent.vue` | 405 | 383 | Pass |

`frontend/src/v2/composables/useBrowserDownloadQueue/index.ts` is explicitly
exempt: it was not changed for this correction and had already decreased from
691 to 664 lines.

## Extraction Responsibilities and Order

| New module | Single responsibility |
| --- | --- |
| `responses/download_manifest_delivery.py` | Manifest attachment response schema |
| `responses/catalog_lifecycle.py` | Catalog-removal request and response schemas |
| `responses/rom_version_conflict.py` | Bounded ROM version-conflict response schema |
| `database/download_manifest_preflight.py` | Authorized manifest member to ZIP source translation |
| `download_manifest_delivery.py` | ZIP cache resolution and source closing |
| `roms/catalog_removal.py` | Catalog-removal route iteration and response orchestration |
| `database/catalog_scan_exclusions.py` | Transaction-aware durable exact-exclusion persistence |
| `filesystem/catalog_scan_exclusions.py` | Read-side scan candidate exclusion filtering |
| `roms/version_conflict.py` | Bounded completed-scan replacement conflict conversion |
| `database/rom_version_tracking.py` | Before and after ROM mutation version tracking |
| `metadata/sony_serials.py` | Provider-aware PS3 search-term preparation |
| `services/api/catalogRemoval.ts` | Catalog-removal client transport |
| `useCatalogRemovalDialog` | Catalog-removal dialog state and retry ownership |
| `useMatchRomFeedback` | Match dialog feedback lifecycle and snackbar presentation |
| `SelectedManifestMembers.vue` | Selected download member summary presentation |
| `useScanSelectionSummary` | Reactive scan provider and platform selection summary |
| `useClassicMatchUpdate` | Focused classic-match update handling |
| `ScanProviderChip.vue` | Scan provider-chip label presentation |
| `ScanHashMatcher.vue` | Hash-blocked scan-match presentation |

The dependency order was response contracts first, then manifest and catalog
owners, followed by version conflicts. Provider and frontend extractions were
independent after their respective contracts were available.

The dependency order was response contracts first, then manifest and catalog
owners, followed by version conflicts. Provider and frontend extractions were
independent after their respective contracts were available.

## Documentation Decision

No additional architecture documentation was needed for this line-limit-only
correction. The extractions preserve documented routes, contracts, and user
workflows; the existing Phase 52 documentation updates remain accurate and
the modules above have focused, discoverable ownership.

## Verification Evidence

- Scoped `trunk check` over the 36 files changed by the seven extraction
  commits completed with no new issues. It reported six pre-existing issues.
- `frontend/npm run typecheck` completed successfully.
- `frontend/npm run build` completed successfully. Vite emitted existing
  Lightning CSS `:deep` notices, a dependency `eval` warning for
  `vue3-pdf-app`, and chunk-size warnings, but exited successfully.
- `git diff --check 5227108ff01cb208b22b1bf1c1ee49e2cf633a38..HEAD` completed
  with no whitespace errors.
- No tests, test fixtures, browser automation, service restart, deployment,
  NAS access, generated API refresh, or quality-gate suppression was run or
  introduced.
