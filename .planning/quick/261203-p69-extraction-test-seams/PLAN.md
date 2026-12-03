---
quick_task: 261203-p69
title: "Repair extraction test seams from full regression"
status: complete
job_id: "261203-eb68"
phase_dir: ".planning/phases/57-za-ps3-title-id-identification-scanner-reconciliation-and-sh"
files_modified:
  - backend/tests/handler/test_scan_description_integration.py
  - backend/tests/handler/test_scan_media_publication.py
  - backend/tests/integration/test_legacy_migration.py
  - .planning/STATE.md
autonomous: true
---

# Quick Task 261203-p69: Repair extraction test seams from full regression

## Cause

The scan-handler compatibility facade deliberately no longer owns write-fence,
provider-adapter, media-publication, or storage-boundary internals. Three
existing tests still monkeypatch or inspect those former implementation details.

## Tasks

1. Retarget scanner integration test doubles to the owning extracted modules.
2. Keep the provider-media test representative across primary and secondary
   providers without relying on compatibility-facade internals.
3. Inspect the mapping executor, rather than the facade, for the SCAN storage
   operation contract.
4. Run only the three directly affected backend test files and scoped linting.

## Acceptance Criteria

- Tests keep their runtime behavior checks and no gate is weakened.
- No product code, production data, provider configuration, release, merge, or
  full suite changes.
