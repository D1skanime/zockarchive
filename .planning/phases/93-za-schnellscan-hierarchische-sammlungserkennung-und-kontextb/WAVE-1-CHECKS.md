# Wave 1 checks

Tested commits: `de740033f` and `11dbc0856`; summaries `1c5f36418` and `d61e1f2ba`.

- Plan 01: scoped Trunk, Python 3.13 compilation, diff check and isolated temporary structure probes passed. Probes covered GB files, mixed content, CUE/GDI/M3U groups, Dreamcast discs, PS3 marker, PC installer and an unsafe reference. See 93-01-SUMMARY.md for the evidence and limits.
- Plan 02: scoped Trunk, Python 3.13 compilation, diff check and isolated SQLite migration upgrade/downgrade passed. Alembic CLI heads was not run successfully without runtime configuration; sole previous head was established by static analysis. See 93-02-SUMMARY.md.
- Dependencies: inventory must supply trustworthy platform-specific primary extensions and complete fresh versioned evidence. No integration has been tested yet. MariaDB/PostgreSQL concurrency is not verified. No browser, NAS, provider, new tests or suites were used.
- Story count: `ki-storybook-check za --base main --job 261230-4d35 --wave 1` passed; evidence `.planning/ki-run/261230-4d35.storybook-waves.json`.

## Bausteine und Storybook

nichts Sichtbares: Wave 1 implements backend classification and decision persistence only.
