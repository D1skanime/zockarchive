---
quick_id: 261211-retain-isolated-learning-uat
title: Retain isolated manual-learning UAT through supervisor cleanup
status: complete
date: 2026-12-11
---

# Retain isolated manual-learning UAT through supervisor cleanup

## Root cause

The previous UAT registration was written to global `/tmp/ki-uat-keep.txt`.
The supervisor deliberately reads only
`<job-dir>/tmp/ki-uat-keep.txt`, so its 14:14 UTC cleanup found no kept UAT
resource and removed the tracked Compose project and eight named volumes. The
old synthetic state is therefore not claimed as restored.

## Result

- The only effective keep file is now the explicit job-local file. It contains
  `compose za-metadata-learning-uat` and `path metadata-learning-uat`; no
  unrelated global keep file was changed.
- The existing synthetic UAT definition was copied into the job-local retained
  path and recreated on `http://127.0.0.1:3314` with its isolated MariaDB,
  Valkey, network, named volumes, library, media, provider runtime
  configuration and distinct UAT cookie configuration.
- The seed was run idempotently. The normal local LaunchBox provider returned
  the stable comparison pair 9102 / 9106. The fresh UAT has no inherited user,
  login or learning state, so a human must create a new ordinary test account.
- The supervisor's own `read_uat_keep(job_dir)` and a `keep_uat=True` cleanup
  dry-run retained the Compose project, all three containers, eight named
  volumes and the job-local fixture directory. Nothing was removed by the
  dry-run.

## Verification

- The isolated frontend and `/api/heartbeat` both returned HTTP 200 after the
  retained rebuild.
- No Dev/production database, library, media, identity, stack, volume,
  network or configuration was modified.
- No browser automation, test suite, new test, full regression, live-provider
  request, merge, push or release was run. Human live UAT remains pending.
- Scanner consumption remains deferred to Phase 72 and was not implemented.
