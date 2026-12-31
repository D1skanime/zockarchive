# Wave 4 checks

Stand: f316ae1f8. Isolated actual decorated writers: sync_rom_files and sync_rom_components on PostgreSQL 16 (REPEATABLE READ writer) and MariaDB 11.3.2 (READ COMMITTED); add_rom_user and new explicit-owner add_rom_file on MariaDB. They waited against the held fence and proceeded after commit or rollback. Existing delete_rom was probed on PostgreSQL without added integration. Synthetic schema and empty children limit the evidence; full schema, populated relations, owner reassignment, prior snapshots, other writers and scan lock order remain open. See 94-04-SUMMARY.md and 94-BOUNDARIES.md for commands and results. Compileall, scoped Trunk and diff check passed. The correction guard remains closed. Earlier evidence remains valid.

## Bausteine und Storybook

nichts Sichtbares: backend writer fencing. `ki-storybook-check za --base main --job 261231-021c --wave 4` reported Storybook vollständig. No stories require human inspection in this wave.
