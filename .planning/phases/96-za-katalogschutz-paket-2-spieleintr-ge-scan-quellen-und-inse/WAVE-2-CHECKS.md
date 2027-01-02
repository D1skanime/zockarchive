# Wave 2 checks

Stand: c50c2f41c. Details and exact isolated probe names: 96-02-PARTIAL.md. Plan 02 remains open: the full independent RQ scan and complete retry discovery from an unmodified original checkpoint are not demonstrated.

- MariaDB real RQ quick scan with provider fakes: passed. Deterministically synchronized correction race: actual lock wait, conflict after commit, original source not reinserted: passed.
- MariaDB focused existing retry and finalization cases: passed, including cancellation and rollback. Recovery through a restarted RQ worker to saved description passed with a prepared checkpoint and simulated rediscovered candidate.
- PostgreSQL targeted source insert, rollback, rebind, physical alias and source revision probes: passed. Simulated non-folder entry through real RQ worker passed for unchanged and stale state; simulated hash reassociation passed.
- MariaDB real checked_scan_write on source B committed while a source A mutation held the same platform and root, before A rollback: passed. A complete concurrent RQ scan of B is not proven. The earlier attempt had no retained raw evidence; it was not repeated after its one retry.
- Review found and fixes addressed source aliases, shared scope, stale non-folder merge and recovery incarnation. A failed ScreenScraper DNS resolution was inadvertently attempted from the isolated internal network. No repeat; subsequent probes blocked external DNS and stubbed providers.
- Focused formatting/lint hooks and project-Python compileall passed. See 96-02-PARTIAL.md for exact commands, limits and dependencies. No full suite or browser used.
- `$KI_HOME/bin/ki-storybook-check za --base main --job 270102-22d4 --wave 2`: Storybook vollständig.

## Bausteine und Storybook

nichts Sichtbares: Backend-only; no stories to inspect.
