# Wave 3 checks

Stand: dd5095a01, implementation c7d4ef14d. Isolated PostgreSQL 16.15 and MariaDB 11.3.2 two-session probes passed ordered locks, NOWAIT conflict, commit/rollback release, current scalar after prior read and rejection of REPEATABLE READ. Compileall with isolated cache, scoped Trunk and diff check passed. See 94-03-SUMMARY.md for exact commands and evidence. MySQL, real integrated writers and indirect relations remain unproven; correction activation remains blocked. Existing writers must retain behavior under their default isolation. Prior wave evidence remains valid.

## Bausteine und Storybook

nichts Sichtbares: backend transaction fence only. `ki-storybook-check za --base main --job 261231-021c --wave 3` reported Storybook vollständig. No stories require human inspection in this wave.
