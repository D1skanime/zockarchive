---
quick_id: 261210-quality-gate-job-mapping
status: in_progress
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
---

# Quality gate: persist job-to-phase mapping

## Cause

The required mapping file already existed locally, but `.planning/` is ignored
and it was never force-added to Git. The quality gate therefore could not see
the binding between job `261210-cd9d` and Phase 67.

## Plan

1. Confirm the existing mapping has exactly `job_id` and `phase_dir` values
   for this job and its Phase 67 GSD artifact directory.
2. Force-add the mapping and this Quick-task record so the binding is available
   to the quality gate after commit.
3. Validate JSON syntax and staged content. Do not run tests.

## Scope limits

No product source, tests, runtime data, Docker resources, browser tooling, or
external services are involved.
