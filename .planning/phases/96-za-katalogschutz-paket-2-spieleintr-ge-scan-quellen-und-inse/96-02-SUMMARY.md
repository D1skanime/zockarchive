---
phase: 96-za-katalogschutz-paket-2-spieleintr-ge-scan-quellen-und-inse
plan: "02"
subsystem: scan
tags: [catalog, source-identity, scan, retry]
requires: [96-01, phase-94, phase-95]
provides: [scan-publication-source-fence, retry-provenance]
affects: [scan-publication, scan-recovery, catalog-source-mutation]
tech-stack:
  added: []
  patterns: [transaction-owned-identity-fence, current-state-revalidation]
key-files:
  created: [backend/handler/scan_catalog_evidence.py, backend/handler/scan_nonfolder_guard.py, backend/handler/scan_folder_retry_resume.py]
  modified: [backend/handler/scan_folder_write_guard.py, backend/handler/database/scan_write_fence.py, docs/BACKEND_ARCHITECTURE.md]
key-decisions:
  - Scans revalidate loaded source evidence under the same transaction-owned logical and physical identity fence as catalog changes.
  - Recovery binds a pending retry to its own recorded ROM ID and incarnation.
  - Existing coverage guards remain closed.
completed: 2027-01-02
---

# Phase 96 Plan 02: Fenced scan publication and recovery

Scan transactions reserve source identity and recheck current ownership before publication; recovery reconstructs pending retries under the same guard.

## Implementation

- Folder and non-folder identification prepare the source scope inside checked scan writes. The source evidence includes loaded row state and incarnation, is advanced only after successful commit, and survives rollback without claiming unpublished state. Reassociation locks old and new logical keys and the stored physical alias.
- Finalization and resumed completed results check their current folder authority. Recovery checks mapping, path, ROM ID and incarnation against the operation's own game checkpoint. A pending description for a non-Windows or single-file source is reconstructed as well; missing identity or changed ownership fails closed.
- Architecture records the transactional contract. The existing guards remain closed: this package does not assert coverage of all catalog readers and writers.

## Evidence

- Existing Wave 2 evidence includes isolated MariaDB real RQ scan with an observed lock wait and conflict following a correction, PostgreSQL lock/rebind/rollback probes, and existing focused finalization and retry checks. The originally prepared Windows recovery probe and simulated non-folder bindings remain explicitly limited as recorded in `96-02-PARTIAL.md` and `WAVE-2-CHECKS.md`.
- On commit `19439db2a`, `PYTHONPYCACHEPREFIX="$TMPDIR/za96-pycache" .venv/bin/python "$TMPDIR/za96-natural-run.py"` passed in an isolated MariaDB/Redis harness. The first real RQ worker independently produced its pending retry checkpoint with ROM ID and incarnation, then was interrupted before dispatch. Recovery and a second real RQ worker reconstructed and published the fixed fake provider description without modifying that checkpoint or fabricating its candidate. Provider calls and external DNS were blocked. The temporary harness is job-local and not a permanent test.
- On commit `045ee5809`, `python3 "$TMPDIR/za96-independent-run.py"` passed: a real, file-scoped MariaDB/RQ quick scan B completed with one scanned ROM while correction A retained its source transaction on the same platform and storage root. A and B were in separate mapping subdirectories. The observer confirmed A remained open and unchanged until B completed, then A rolled back. Provider fakes and external DNS blocking were used.
- `compileall` and `trunk check` for the changed retry module and architecture passed. No browser, full suite, shared catalog or NAS was used.

## Deviations

- The proposed metadata pipeline files were not the actual common transaction boundary; checked write guards and source evidence own that boundary instead.
- MariaDB eager locking of joined platform rows unnecessarily serialized independent scans; the owning lock queries were narrowed in `045ee5809`.
- A discovered restart gap rejected non-Windows pending descriptions. It was fixed in `19439db2a` and verified by the naturally generated checkpoint above.
- New production modules remain focused; legacy large modules retain their existing boundaries rather than receiving a second scan lifecycle. Detailed inventory and earlier evidence remain in `96-SOURCE-AUDIT.md`, `96-02-PARTIAL.md`, and the Wave reports.

## Self-Check: PASSED

- Commits `19439db2a` and `045ee5809` exist and contain the retry recovery and independent-scan corrections.
- The evidence above is limited to cooperating writers and the cases explicitly identified; it does not open the catalog guards.
