---
type: quick
id: 261204-cws
slug: add-post-uat-direct-regression-coverage
status: planned
job_id: 261203-57ce
phase_dir: .planning/phases/58-za-ps3-scanabbr-che-und-doppelte-katalogeintr-ge-nach-umbene
---

# Post-UAT direct regression coverage for Phase 58

## Scope

The human has accepted the Phase-58 behaviour. Add only backend test files for
the remaining direct contracts. Do not edit product code, fixtures used by the
Dev evidence, migrations, or runtime configuration. Do not repeat the Dev or
browser procedure and do not run a complete suite.

Already covered and therefore not duplicated: the real mapped-capability SFO
tests already cover a valid SFO, missing SFO, the 65,537-byte bound, the exact
`binary_file().read(64 * 1024 + 1)` request, and missing-versus-denied/unsafe
storage failures. The accepted Dev/browser record already proves baseline,
same-inode rename, idempotence, independent-copy separation, and note
retention. This quick task adds regression contracts at the persistence and
mapping-revision seams that those tests do not directly retain.

## Tasks

1. **Cover the mapped SFO stale-mapping error boundary.**
   - Modify only `backend/tests/handler/filesystem/test_roms_handler_scan_evidence.py`.
   - Using its real `StorageRoot` / `PlatformStorageMapping` / `FSRomsHandler`
     setup, make the capability validation observe a mapping revision change
     before `PARAM.SFO` is read. Assert the typed mapping-resolution failure
     propagates, rather than being converted to optional missing metadata.
     Retain the existing real-capability tests unchanged; do not replace them
     with a `BytesIO` or mocked `ReadCapability` contract.

2. **Add database-backed descriptor identity lifecycle regressions.**
   - Create `backend/tests/handler/database/test_rom_source_identity_handler.py`
     and, only if a shared existing fixture must be imported, use it without
     changing fixture or production files.
   - Persist a descriptor identity for an active ROM, mark that ROM missing,
     then call the real source-identity rebind handler for a spaces-to-dots
     target. Assert it returns the same ROM ID, reactivates that row, and
     changes only the mapped filesystem name/path.
   - Assert an already-active descriptor owner cannot be rebound, a different
     device/inode identity produces no owner, and ambiguous/no-proof input
     returns no recovery. These cases protect the accepted independent-copy
     result and the conservative historical-7068/7069 rule without asserting
     a merge from metadata, title, or identical content hashes.

3. **Run only the direct regression selection and record actual results.**
   - Run:
     `python3 backend/tools/phase34.py backend --dialect mariadb tests/handler/filesystem/test_roms_handler_scan_evidence.py tests/handler/database/test_rom_source_identity_handler.py tests/handler/test_phase58_mapping_rename.py tests/handler/test_scan_mapping_identity_recovery.py -q`
   - Run `trunk check` only on the changed test files and `git diff --check`.
     If a new assertion discovers a product defect, stop and report it as a
     product-code blocker instead of weakening, skipping, or changing that
     assertion. Otherwise write `261204-cws-SUMMARY.md` with exact focused
     results, the existing accepted Dev/browser evidence as prior evidence,
     and the known historical-pair limitation; then commit only test and
     GSD-artifact changes.

## Completion evidence

- No product file changes.
- Focused tests prove stale mapping errors are not optional SFO absence and
  descriptor proof is the sole authority for a missing-row rebind.
- The summary distinguishes newly executed automated tests from already
  accepted Dev/browser evidence and does not claim a production release,
  production UAT, media preservation, or an automatic 7068/7069 merge.
