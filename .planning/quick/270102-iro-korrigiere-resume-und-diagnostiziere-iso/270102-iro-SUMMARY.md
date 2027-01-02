---
phase: 96
plan: quick-270102-iro
status: complete
---

# Resume and isolated source-lock diagnosis

The resume transaction snapshots every reusable ROM, reserves all logical and physical source identities in canonical order, then revalidates each source and loaded ROM before checkpoint reuse. The lock diagnostic checks the first sorted shared identity, not only the logical digest. It reports both identity digests, observed keys and lock modes and retains strict table, primary-key and exclusive-mode assertions.

## Verification

- `PYTHONDONTWRITEBYTECODE=1 python3 backend/tools/za_catalog_source_uat.py --collection`: both actual restricted RQ quick-scan commit races passed. Each observed X/X waiting on the same expected `catalog_source_locks.PRIMARY` record, committed the correction and rejected stale scan evidence. Overwrite retained both rows and the corrected ROM ID; missing inserted exactly one matching row with physical identity.
- `bash "$TMPDIR/za96-resume-probe-run.sh"`: disposable PostgreSQL probe passed for two source identities and unchanged ROM evidence, an observed database lock wait with a concurrent ROM change rejected, and direct two-entry `remaining_folder_entries` orchestration. The orchestration probe substitutes mapping/inventory checks and runs the real source fence and evidence against PostgreSQL. The probe and runner are retained for the accompanying session.
- `trunk check` on the five changed Python files passed. `git diff --check` passed. No new persistent tests or test suite was added.
- The independent 02.01.2027 collection rollback evidence is retained; rollback behavior was not modified or rerun. Initial diagnosis revealed the physical key can sort before the logical key; earlier diagnostic attempts failed before commit due to the incorrect assertion and a transient probe-instrumentation ordering regression, corrected before the passing runs.

## Boundaries

No browser harness, external service, NAS, shared catalog or full scan was used. Visual verification remains with the accompanying session. Existing guards remain closed. The earlier PostgreSQL conversion probe remains separate from the restricted quick-scan races.
