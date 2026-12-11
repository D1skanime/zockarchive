---
quick_id: 261211-rebuild-isolated-learning-uat
title: Rebuild retained isolated manual-learning UAT
status: complete
date: 2026-12-11
---

# Rebuild retained isolated manual-learning UAT

## Result

- The old UAT cannot be restored: the recorded cleanup at 13:46 UTC took down
  the unregistered `za-metadata-learning-uat` Compose project, removed its
  named UAT volumes, and removed its temporary UAT directory. No UAT entry was
  present in the supported keep file, so neither an old login nor old learning
  evidence is claimed as retained.
- A new synthetic-only UAT stack is available at `http://127.0.0.1:3314` with
  its own MariaDB, Valkey, network, named volumes, library and media state.
  Its session and CSRF cookie names remain distinct from Dev. The required
  provider settings were copied only into the UAT runtime configuration; no
  values are tracked or reported.
- The normal local LaunchBox path deterministically returns both comparable
  candidates for the unseen-similar case (9102 / 9106) and the A-to-B case
  (9103 / 9104). Synthetic NES and SNES fixture rows include the expected
  platform identifiers, and the guide separates them from bounded manual IGDB
  smoke cases.
- The supported keep file now retains the UAT Compose project, its three
  containers, named volumes, network, and `metadata-learning-uat` temporary
  directory for the pending human UAT.

## Verification

- The isolated frontend and heartbeat endpoints both returned HTTP 200.
- The synthetic seed ran twice idempotently. Direct normal-provider probes
  confirmed the two LaunchBox candidate pairs above.
- No Dev/production database, library, media, identity, volume, network or
  configuration was modified. No browser automation, test suite, new test,
  full regression, mass provider request, merge, push or release ran.

## Handoff

The fresh baseline, case IDs and manual sequence are in
`/tmp/metadata-learning-uat/UAT-GUIDE.md`. The normal first-account setup is
required; no existing account or password was copied. This task deliberately
does not claim the human live UAT passed. Scanner learning remains only the
deferred Phase 72 backlog item.
