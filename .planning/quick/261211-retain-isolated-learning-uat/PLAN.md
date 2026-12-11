---
quick_id: 261211-retain-isolated-learning-uat
title: Retain isolated manual-learning UAT through supervisor cleanup
status: complete
---

# Retain isolated manual-learning UAT through supervisor cleanup

1. Verify the supervisor's explicit job-local keep file and document the
   prior path mismatch without touching the unrelated global `/tmp` keep file.
2. Use the existing synthetic-only Compose definition and fixtures to rebuild
   the isolated UAT stack, with its separate database, Valkey, volumes,
   network, library, media, and distinct cookie configuration.
3. Confirm the same job-local keep reader and its cleanup dry-run preserve the
   Compose project, then record the fresh baseline, UAT address and human
   handoff without secrets or a claim of UAT acceptance.

## Acceptance criteria

- `ki.dockertrack.read_uat_keep(job_dir)` reads `za-metadata-learning-uat`
  from the explicit job path.
- The supported cleanup dry-run classifies the UAT Compose project as kept.
- `http://127.0.0.1:3314` and its API are reachable after the retained startup.
- No Dev/production data, configuration, identity, stack, volume, or network
  is altered. Scanner learning remains deferred to Phase 72.
