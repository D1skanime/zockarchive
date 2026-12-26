---
quick_id: 261224-migration-0172-existing-mariadb-repair
title: Repair migration 0172 on existing MariaDB learning data
status: in_progress
job_id: 261224-3ae8
---

# Repair the existing-MariaDB upgrade path for migration 0172

## Scope

Repair the `0172_provider_qualified_learning_links` Alembic upgrade so an
existing MariaDB database with retained metadata-learning links can migrate
without dropping an index that currently supports a foreign-key constraint.
The repair must tolerate the DDL state left by an interrupted earlier attempt.
It must not reset the database or delete learning events, learning links,
media, or Game Boy catalog entries. It uses the established ki-run/Portainer
deployment path only, preserves its environment, bind mounts, ports, volumes,
and stack topology, and does not use raw repository Compose commands.

Browser inspection is deliberately excluded: ZA has `visual_check = false`, so
the human owns browser UAT. No tests are created or executed before that UAT.

## Steps

1. Before any database-writing or deployment operation, record the active
   `ki-run` status, canonical checkout, branch, and current Alembic revision
   without emitting configuration values. Create and verify a recoverable
   existing-state backup through the already approved ZA ki-run/Portainer
   maintenance path, covering the MariaDB schema and durable application data
   needed to restore metadata-learning rows. Store only the protected backup
   location and integrity/creation result in the Quick summary, never secrets,
   environment values, SQL dumps, ROM bytes, media bytes, or NAS paths. Stop
   rather than applying migration DDL if this backup cannot be confirmed.

2. Update `backend/alembic/versions/0172_provider_qualified_learning_links.py`
   and, only if needed for concise current-contract documentation,
   `docs/BACKEND_ARCHITECTURE.md`. Use online schema inspection to recognize
   the legacy context index/constraint and the replacement provider-qualified
   index/constraint by name and shape. On MariaDB/MySQL, ensure the replacement
   provider-qualified unique key and an explicit legacy-shape FK support index
   exist before attempting to remove the legacy context key, so a foreign key
   never loses its required parent-side index.
   Inspect dependent foreign keys before mutation and retain or recreate them
   in a compatible order if the server requires it. Do not assume foreign-key
   names, do not use `DROP ... IF EXISTS` syntax that MariaDB does not support,
   and do not remove rows to make DDL succeed.

3. Make every DDL stage restart-safe for the partially applied states that can
   occur because MariaDB autocommits schema changes: legacy key present or
   absent; target key present or absent; candidate target index present or
   absent; and derived projections already cleared or rebuilt. The completed
   upgrade must have exactly the provider-qualified unique link key and the
   bounded candidate target index, while retaining all event-ledger records
   and rebuilding only derived projections from active, non-retracted events.
   Keep downgrade behavior coherent with the actual constraint/index forms.
   Add a concise domain explanation that derived links may be rebuilt but the
   event ledger is durable, and that the replacement key must be established
   before retiring its legacy prefix. If a following, already-pending migration
   exposes the same MariaDB auto-FK-index behavior during this restart, repair
   that adjacent migration with the same idempotent ordering so the authorized
   Dev startup can finish.

4. Run only the affected static checks (Python compilation for the migration,
   scoped Trunk for changed source/documentation where applicable, and
   `git diff --check`); do not create or run tests. Inspect the planned diff
   and database migration log without secrets. Before the commit, invoke the
   configured ZA `uat_prepare` route, namely the existing central
   Portainer-ki-run adapter, to restart the already existing Dev application.
   Do not run raw `docker compose up` or alter Portainer configuration. Capture
   evidence that migration 0172 completes and the application reaches its
   normal ready state, then run `ki-run status` and record the actual state.
   Write `SUMMARY.md` and update the existing Quick Tasks table in `STATE.md`;
   commit the code, documentation, and Quick artifacts with a concise German
   subject. Do not claim that the human's Live-UAT has passed.

## Acceptance criteria

- A pre-write, recoverable backup of the existing Dev MariaDB state is
  confirmed through the approved ki-run/Portainer path.
- An existing database that still has
  `uq_metadata_learning_link_context` upgrades by establishing a compatible
  replacement key and legacy-shape FK support index before retiring the legacy
  key, without an FK/index drop failure and without deleting durable learning
  evidence.
- Restarting after a partial 0172 DDL attempt converges to the expected schema
  and derived projections rather than failing on an already-present or
  already-absent object.
- The existing Dev service is restarted only via `uat_prepare` and has an
  evidenced successful migration/application start. Human browser UAT remains
  pending.
