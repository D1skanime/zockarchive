# Wave 8 checks: reconciliation

- Inspected runtime revision `93c29e39f`; later commits through `ead0291af`
  contain wave documentation. Earlier observations retain the tested revision,
  substitutions and limits recorded in Waves 1–7.
- Temporary `$TMPDIR/wave8_probe.py`, command and fixture details are in
  `95-READER-HANDOFF.md`. Actual metadata-ID and hash handlers and the wrapped
  screenshot download passed normal and injected restricted cases. The lookup
  used synthetic unconstrained SQLite; screenshot handler, path and permission
  dependencies were substituted. No HTTP middleware or supported engine proof.
- Actual music track and four facet handlers exposed both invented ROMs under
  restricted policy: a concrete open finding, sent to the orchestrator for
  gsd-quick. The first run also revealed the fixture's text affinity; the final
  probe converts IDs for comparison and reproduces the restriction failure.
  This wave is not a passing package-completion gate until that finding is
  corrected and its affected cases rerun.
- Static inspection confirms both guards remain unconditional raises; no
  policy is enabled. Earlier cache evidence retains the stale-fill and real
  Redis/isolation limitations in Wave 2. No new permanent test, browser,
  external service, actual data, NAS or deployment was used.
- `git diff --check`: to be checked at commit. No new application behavior or
  architecture change is introduced by this reconciliation; existing domain
  documentation remains as delivered by the earlier waves.

## Bausteine und Storybook

nichts Sichtbares: Backend-only. The orchestrator runs the wave counter.
