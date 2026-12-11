---
id: 261211-metadata-learning-isolated-uat
status: complete
---

# Isolated metadata-learning UAT provisioning

An isolated retained Compose environment now serves the learning UAT at
`http://127.0.0.1:3314`. It owns separate MariaDB, Valkey, runtime volumes,
resources, and a read-only synthetic library. The existing Dev stack, its
database, media, and library were not changed.

The candidate source is a local LaunchBox XML fixture mounted only into this
environment. It supplies deterministic candidates for exact reuse, unseen
similar spelling, an A-to-B provider replacement, retraction, sequel, serial,
region, absent-candidate, and cross-platform cases without provider credentials
or external network access. The initial learning-link list is empty; all
learning evidence is created by the human's deliberate UI actions.

`$TMPDIR/metadata-learning-uat/UAT-GUIDE.md` records the non-secret address,
case IDs, normal first-run authentication route, and manual before/after
checklist. `$TMPDIR/ki-uat-keep.txt` retains the exact Compose project and its
temporary source directory for live UAT.

Verification completed: service health, backend heartbeat through the exposed
Vite route, idempotent synthetic seeding, and direct local-candidate resolution.
Frontend typecheck and production build passed. The build retained existing
CSS `:deep`, third-party PDF `eval`, and chunk-size warnings. No tests or test
suites ran, no browser automation or browser inspection was performed under the
project's human-UAT rule, and no claim of UAT approval is made.
