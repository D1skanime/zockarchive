---
id: 261222-dlc-overview-line-limit
title: Extract the DLC overview from the detail shell
status: complete
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Plan

The quality gate reports that `PcDlcDetail.vue` exceeds the 450-line runtime
limit after the catalog-link UI was added. Extract the self-contained overview
tab into a GameDetails feature composite. The child owns description resolution,
the local-description dialog, catalog-link controls, facts, and overview media;
the detail shell keeps routing, tabs, cover presentation, and the matcher menu.

## Execution

1. Create `PcDlcOverview.vue` with the overview's state, presentation, and
   refresh event while preserving local, catalog, and provider resolution.
2. Replace the inline overview in `PcDlcDetail.vue`, moving only the matching
   scoped styles so both components retain their current responsive appearance.
3. Run formatting, frontend typecheck, a focused Trunk check, and diff checks.
   Do not add or run tests before Root UAT.
4. Record the real verification result in `SUMMARY.md` and update `STATE.md`.
