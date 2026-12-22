---
title: Repair catalog UAT download rollback and Dev scan preparation
status: complete
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Repair catalog UAT download rollback and Dev scan preparation

## Result

The export endpoint already returned the complete V1 package. The settings
surface attempted to download its manifest and shard in one automatic burst,
which Chromium can block after the first file. It now keeps the returned
package in the private draft view and shows one explicit user-initiated download
control for `manifest.json` and one for each JSONL shard. It never reports a
package as completely downloaded before the operator chooses every listed file.

Normal activation remains restricted to verified generations. The rollback
route now selects a retired generation only when its stored entry count still
matches the generation projection, atomically retiring the current generation
in the same namespace. The retained Dev state was restored safely: generation
2 is active and generation 3 is retired, both with two entries.

The catalog Dev source is deliberately mounted read-only in the container. The
existing ignored `Games` bind source now contains only the two tracked tiny
Cyberpunk marker files under `win/roms`, which makes the established Structure
B platform detection resolve `win`. No scan was started, no existing fixture
was overwritten, and no database seed or automatic bootstrap was added.

## Verification

- Actual saved draft export produced one manifest-named `entries-00001.jsonl`
  shard and `validate_package_files` accepted the complete package.
- The controlled rollback of generation 2 completed, leaving `(2, active, 2)`
  and `(3, retired, 2)`.
- Existing Dev scan preparation resolves Structure B and the platform list to
  `win`; the most recent scan remains completed.
- `uv run python -m compileall -q handler/database/metadata_catalog_handler.py endpoints/metadata_catalog.py`
- `npm run typecheck`
- `npm run build`
- Focused `trunk check` over the changed backend, frontend, and documentation.

No tests, new scan, browser automation, stack restart, or alternate runtime
were used.

## Root UAT continuation

1. In **Metadata sources**, export the retained Cyberpunk draft. Click the now
   visible download controls separately for `manifest.json` and
   `entries-00001.jsonl`, then select exactly those two downloaded files in
   the import controls. Confirm staging before any activation.
2. Confirm generation 2 is already active. Activate generation 3 only when
   testing the update, then use **Activate** on retired generation 2 again.
   It now invokes the explicit rollback path and must make generation 2 active.
3. For the existing Cyberpunk refresh flow, use the prepared read-only source
   markers under the established Dev `win/roms/Cyberpunk 2077` layout. Start no
   second scan while an operation is active.
