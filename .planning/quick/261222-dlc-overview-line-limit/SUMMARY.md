---
id: 261222-dlc-overview-line-limit
title: Extract the DLC overview from the detail shell
status: complete
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Summary

`PcDlcDetail.vue` exceeded the 450-line quality limit after the catalog-link
surface was added. The overview tab is now the focused `PcDlcOverview.vue`
feature composite. It owns description resolution, the existing localized
editor dialog, component catalog-link controls, facts, and overview media. The
detail shell remains responsible for its route-aware tab state, cover, and
matcher actions.

The extraction preserves the existing local, catalog, provider description
priority and bubbles overview mutations through the detail refresh event. The
source file is now 357 lines and the new coherent overview component is 219
lines. No documentation change was needed because the UI contract and catalog
data flow are unchanged; this is an internal responsibility extraction.

## Verification

- `trunk fmt src/v2/components/GameDetails/PcDlcDetail.vue src/v2/components/GameDetails/PcDlcOverview.vue`
- `npm run typecheck`
- `trunk check frontend/src/v2/components/GameDetails/PcDlcDetail.vue frontend/src/v2/components/GameDetails/PcDlcOverview.vue`
- `git diff --check`

No tests were added or run before Root UAT, as required. Root owns browser
validation of the existing DLC catalog-link and localized description flow.

## Commit

`cb8fc6cff refactor: DLC-Uebersicht aus Detailansicht auslagern`
