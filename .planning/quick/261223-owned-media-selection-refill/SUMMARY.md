---
quick_id: 261223-owned-media-selection-refill
job_id: 261223-d4e0
status: complete
---

# Quick task: Automatic owned-media selection refill

## Umsetzung

- Added the persistent `automatic_pending` role origin. It records an
  automatic first-selection role that had no eligible candidate, without
  conflating it with a manual clear.
- Moved locked automatic selection lifecycle work into
  `roms_media_auto_selection.py`. Pending Hero and Logo roles activate after a
  later regular publication. Automatic Overview and Background selections
  append stable, duplicate-free eligible media only until their maximum of
  five, without replacing prior automatic choices.
- Bound the lifecycle to existing provider, upload and Steam publication
  boundaries. Steam records only its own empty-gallery initialization as
  automatic. Legacy unknown selections stay conservative and are not
  backfilled or reclassified.
- Updated the backend architecture description and added the compatible schema
  migration for the widened persisted origin value.

## Verifikation

- `PYTHONPYCACHEPREFIX=<TMPDIR> python3 -m compileall -q` passed for every
  changed Python module and migration.
- `git diff --check` passed.
- `roms_media_placements.py` is 337 lines, below the 450-line gate.
- No tests or test suites ran, as required before live acceptance. The first
  compile attempt could not write repository `__pycache__`; the repeat used a
  temporary bytecode cache and passed.

## UAT-Hinweise fuer Root

Root must inspect the existing Dev browser flow on desktop and mobile. Verify:

1. A first assignment without Hero or Logo, followed by normal later media
   publication, activates suitable candidates without a new download.
2. Automatic galleries with one or two images grow after later publication to
   at most five and repeated publication does not reorder or rotate them.
3. A manual selection and a deliberately emptied role remain unchanged,
   independently per Hero, Logo, Overview and Background.

No browser, Docker, database, NAS, provider or deployment interaction was run
by this task because repository policy reserves live browser UAT for Root and
forbids agent runtime changes.
