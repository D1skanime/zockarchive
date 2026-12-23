---
id: 261223-catalog-regression-repair
title: Repair accepted catalog regression failures
status: complete
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Plan

The post-acceptance full regression found no timeout failures. Repair only its
listed tests and any smallest necessary product defect while preserving the
accepted catalog UI and behavior.

## Execution

1. Update DLC-detail and source-authority tests to follow the extracted
   `PcDlcOverview` responsibility, retaining their original semantic checks.
2. Reconcile the locale semantic digests with the deliberately added catalog
   translations, after verifying that every locale has the same new keys.
3. Diagnose the focused description-focus and scan-automation failures, then
   repair tests or product code according to the demonstrated contract.
4. Run only the listed frontend files and the single listed backend test,
   followed by focused static checks. Record actual results and commit.
