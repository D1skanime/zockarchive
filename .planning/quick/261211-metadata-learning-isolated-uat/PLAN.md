---
quick_id: 261211-metadata-learning-isolated-uat
title: Provision isolated metadata-learning UAT
status: in_progress
---

# Provision isolated metadata-learning UAT

1. Reuse the local LaunchBox provider path to supply deterministic, local-only
   metadata candidates. Create a separate Compose project, database, cache,
   and read-only sample library, retaining the normal first-run UAT account
   flow without touching the existing Dev stack or its library.
2. Seed only disposable UAT records that name the exact-reuse, similar-name,
   replacement, retraction, platform, sequel, and serial conflict cases.
   Persist the active learning evidence only through the same repository used
   by the manual lifecycle, then retain the environment for the human to
   perform the UI actions.
3. Record the non-secret address, resource retention manifest, initial case
   IDs, and a reproducible manual before/after checklist. Verify service
   readiness and the scoped UAT data without running a test suite or calling
   external providers.

## Acceptance criteria

- The UAT application is reachable on a dedicated local address and uses a
  separate database, cache, resources, and read-only synthetic library.
- LaunchBox candidates are served from the retained local fixture, with no
  provider credentials or network dependency.
- The retained UAT notes identify the manual flows and expected learning
  effects without recording credentials or secrets.
- `$TMPDIR/ki-uat-keep.txt` lists every resource that must remain for UAT.
