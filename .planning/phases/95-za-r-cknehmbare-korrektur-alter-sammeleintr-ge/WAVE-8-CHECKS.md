# Wave 8 checks: reconciliation

- Inspected runtime revision `93c29e39f`; later commits through `ead0291af`
  contain wave documentation. Earlier observations retain the tested revision,
  substitutions and limits recorded in Waves 1–7.
- Temporary `$TMPDIR/wave8_probe.py`, command and fixture details are in
  `95-READER-HANDOFF.md`. Actual metadata-ID and hash handlers and the wrapped
  screenshot download passed normal and injected restricted cases. The lookup
  used synthetic unconstrained SQLite; screenshot handler, path and permission
  dependencies were substituted. No HTTP middleware or supported engine proof.
- Actual music track and four facet handlers initially exposed both invented
  ROMs under restricted policy. Quick `270101-opu`, commit `aa914f301`, repaired
  the shared predicate. Its adapted temporary probe observed tracks 11/12 and
  all four facets normally, and 11 with its facets under restriction. See its
  SUMMARY for command, synthetic SQLite limitations and assertion adjustment.
- Static inspection confirms both guards remain unconditional raises; no
  policy is enabled. Earlier cache evidence retains the stale-fill and real
  Redis/isolation limitations in Wave 2. No new permanent test, browser,
  external service, actual data, NAS or deployment was used.
- `git diff --check` passed before the initial reconciliation commit. The Quick
  updated the backend architecture and ran scoped Trunk; no other application
  behavior or architecture change is introduced by this reconciliation.

## Bausteine und Storybook

nichts Sichtbares: Backend-only. The orchestrator runs the wave counter.

- Storybook wave counter: `ki-storybook-check za --base main --job 270101-ac35 --wave 8` passed; no visible components.
