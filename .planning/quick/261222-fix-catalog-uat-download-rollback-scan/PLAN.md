---
title: Repair catalog UAT download rollback and Dev scan preparation
status: in_progress
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Repair catalog UAT download rollback and Dev scan preparation

## Goal

Make local catalog export visibly deliver every required V1 file, allow an
explicit rollback to a retired verified generation, and restore only the
existing canonical Dev scan directory required by the Cyberpunk UAT record.

## Steps

1. Replace the browser-blockable burst of individual export downloads with one
   deliberate operator download that contains the V1 manifest and all named
   shards without claiming an incomplete package is usable.
2. Keep normal activation restricted to verified generations while making the
   dedicated rollback route safely reactivate a retired, complete generation in
   the same namespace.
3. Inspect the existing canonical Dev storage binding and scan state, then add
   only missing simulated files/directories under its existing library root.
4. Run targeted static and package checks, document exact Root UAT steps, and
   commit the repair without tests or browser automation.

## Verification

- Validate the exported operator download can reconstruct the exact manifest
  and every manifest-named shard.
- Compile touched backend modules and run frontend typecheck plus focused
  Trunk.
- Do not start another scan, reset data, start a parallel stack, run tests, or
  use browser automation.
