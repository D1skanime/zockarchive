---
status: complete
job_id: 261224-3ae8
phase: 85-za-lerntransfer-reale-gb-befunde-und-community-lernwissen
---

# Existing MariaDB migration repair summary

Before any migration write, a recoverable dump of the existing Dev MariaDB
state was created and integrity-checked in the declared temporary UAT path
`$TMPDIR/za-261224-3ae8-migration-backup`. No ROM, NAS, media, learning-event,
or materialized-learning-link data was reset or deleted.

Migration 0172 now converges partial MariaDB DDL safely: it recognizes named
schema objects by shape, creates the provider-qualified unique link key, then
creates an explicit non-unique legacy-shape FK support index before removing
the old context-only uniqueness key. Candidate rows remain the only cleared
derived projection; durable events and links are refreshed rather than deleted.
The deployment then revealed the same MariaDB auto-FK-index behavior in pending
migration 0173. Its community identity table now creates an explicit generation
FK support index before its wider unique key, making its partial-table restart
safe too.

Focused Python compilation, scoped Trunk, and `git diff --check` passed. The
existing Dev stack was restarted solely through the central Portainer ki-run
adapter. Alembic reached `0173_catalog_learning_evidence`; the existing server,
worker, and Vite process reported readiness, and the existing local HTTP
endpoint returned 200. No tests, browser automation, external provider calls,
NAS access, reset, merge, push, release, or human Live-UAT occurred.
