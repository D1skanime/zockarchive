---
quick_id: 261226-j2q
job_id: 261226-6373
status: complete
phase: 86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden
completed: 2026-12-26
---

# Phase 86 quality gate: Community context and operation evidence

Structured Community `original_context` is now compared against conservatively
parsed filename facts: title plus every present region, language, serial,
edition and sequel signal must agree. Invalid or unsupported syntax stays out
of the exact-reference path; existing lifecycle, personal-link, hash and
provider-response guards are unchanged.

Selected provider operation items now expose only bounded decision attribution,
provider-qualified selected targets, provider observations, and the actual
attempt-scoped media publication state. Media outcome codes are recorded only
from the existing per-ROM publication path; skipped publication is explicitly
`not_attempted` and old media is never treated as a success.

## Changed files

- `backend/handler/metadata/learning/features.py`
- `backend/handler/metadata_catalog/community_evidence_projection.py`
- `backend/handler/scan_metadata_result.py`
- `backend/endpoints/sockets/scan_rom_identification_media.py`
- `backend/endpoints/responses/scan_operations.py`
- `backend/handler/scan_inventory_status.py`

## Static verification

- Passed: focused `python -m compileall` for all Quick-Plan backend targets.
- Passed: focused `trunk check` for the planned backend targets and architecture document.
- Passed: `git diff --check`.

## Documentation

`docs/BACKEND_ARCHITECTURE.md` remains accurate: this change reuses the
existing Community decision, provider-validation, operation-checkpoint and
owned-media publication boundaries, without adding a provider or media path.

## Deferred human UAT

- In the isolated UAT database, verify a structured Game Boy Community context
  yields an exact provider attempt only when every protected signal agrees.
- Inspect normal and completed operation-item pages for Community attribution,
  selected target, provider observation and actual media outcome; verify the
  data logger remains open and a provider 403 remains a failure.

No tests, browser/UAT harness, provider request, Docker/Portainer, database,
NAS, runtime or package-regeneration activity was performed.
