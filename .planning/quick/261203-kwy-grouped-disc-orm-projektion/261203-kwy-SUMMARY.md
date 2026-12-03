---
quick_task: 261203-kwy
status: complete
job_id: 261203-eb68
phase_dir: .planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh
completed: 2026-12-03
---

# Grouped-disc hashing without ORM mutation

## Result

The review finding was correct. `copy.copy()` retained the SQLAlchemy instance
state of the managed `Rom`, so assigning `fs_name` to the copy could invoke the
validator against the real catalog object and dirty its derived filename
columns.

Grouped scans now retain the original `Rom` and pass each physical archive name
as a local `source_name` to the existing scan facade. The hashing helper uses
that name for paths, archive extension selection, hashes, RetroAchievements
paths, and generated `RomFile.file_name`; `_build_rom_file()` still receives
the original catalog `Rom`. No ORM attribute is assigned during this projection.

## Verification

- Focused `uv run mypy --follow-imports=skip` for the three changed filesystem
  modules passed with no issues.
- Scoped `trunk check` for those modules and `git diff --check` passed.
- The changed grouped-disc path contains neither `copy.copy()` nor an
  assignment to `Rom.fs_name`.
- No tests, testsuites, browser run, Docker, external provider calls, or
  production data changes were performed. Browser operation is deliberately
  deferred to human UAT because this job's binding project rule forbids agent
  browser/UAT harness use before acceptance.

## UAT handoff

Scan a Dreamcast Disc-1-plus-Disc-2 archive set repeatedly. Confirm one active
catalog game, one selectable/downloadable row for each physical archive, and
that the canonical ROM's displayed/searchable filename fields still describe
the canonical combined game rather than the final source disc.
