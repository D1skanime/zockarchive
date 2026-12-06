---
quick_id: 261206-hek
title: Reconcile Phase 60 historical regression evidence
status: complete
job_id: 261205-f3bf
---

# Quick Task: Reconcile historical Phase 60 regression evidence

Preserve Gate 09 and Gate 10 evidence, map every previously failed node ID to
its already-green targeted follow-up, and report only genuinely open tests.
Do not run a full regression, repeat passing target tests, change ki-run, or
write verification-state fields.

<tasks>

<task type="auto">
  <name>Inventory historical gates and targeted follow-ups</name>
  <files>.planning/quick/261206-hek-regression-evidence-reconciliation/261206-hek-SUMMARY.md</files>
  <action>Record source files, artifact limitations, Gate 09/10 aggregate successes, original failing IDs, successor commits, targeted pass evidence, the historical skip matrix, and exact remaining gaps. Do not infer individual test or shard results absent from original artifacts.</action>
  <verify><automated>Read only the existing Gate 09, Gate 10, Gate 11, and committed quick summaries.</automated></verify>
  <done>Every original failure has a precise green successor, historical aggregates are labelled as aggregates, and no full-suite claim is made.</done>
</task>

<task type="auto">
  <name>Preserve an immutable job-folder evidence index</name>
  <files>/home/d1sk/ki-run/data/jobs/za/261205-f3bf/evidence/phase60-regression-reconciliation.md, .planning/STATE.md</files>
  <action>Store only file paths and checksums for the original Gate 09, Gate 10, and Gate 11 records in the job folder. Update project state without changing runner state, configuration, or acceptance fields.</action>
  <verify><automated>git diff --check</automated></verify>
  <done>The historical logs remain addressable and the committed GSD summary identifies all open evidence boundaries.</done>
</task>
</tasks>
