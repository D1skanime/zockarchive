# Wave 1 checks

Stand: implementation 12c3fcc07, summary 526bdb077. Preflight: 96-PREFLIGHT.md.

- `$TMPDIR/za96-lock-run.sh`: isolated PostgreSQL source fence, competing missing identities with commit and rollback, independent identities: passed.
- `$TMPDIR/za96-rebind-run.sh`: isolated migrated PostgreSQL, real concurrent add_rom commit and rollback, independent inserts on one platform, persist/rebind, relevant unique conflict and unrelated integrity error, shared/exclusive locks: passed.
- Migration upgrade and downgrade: passed in isolated PostgreSQL. Targeted Trunk checks and commit hook: passed, see 96-01-SUMMARY.md for details.
- Dependencies: source identity and publication paths are prerequisites for Wave 2; no scan, retry, finalization or full integration is proven here. MariaDB/MySQL runtime behavior remains unverified. Guards remain closed.
- `$KI_HOME/bin/ki-storybook-check za --base main --job 270102-22d4 --wave 1`: Storybook vollständig. Generated job wave record is retained.

## Bausteine und Storybook

nichts Sichtbares: Backend-only; no Storybook stories to inspect in this wave.
