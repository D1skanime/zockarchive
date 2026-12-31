---
phase: 93
plan: "04"
subsystem: scanner-execution
tags: [folder-inventory, source-identity, publication-fence, recovery]
requires: ["93-01", "93-02", "93-03"]
provides: ["inventory-bound mapped scanning", "mapping-relative source identity", "overlap-protected publication", "paged scan continuation"]
affects: ["93-05"]
tech-stack:
  added: []
  patterns: ["actor-bound inventory generation", "paged candidates", "per-game publication revalidation"]
key-files:
  created: ["backend/handler/scan_folder_execution.py", "backend/handler/scan_folder_candidates.py", "backend/handler/scan_folder_conflicts.py", "backend/handler/scan_folder_publication.py", "backend/handler/scan_folder_write_guard.py", "backend/handler/scan_folder_resume.py", "backend/handler/scan_folder_retry_resume.py", "backend/utils/rom_source_key.py"]
  modified: ["backend/handler/scan_operation_worker.py", "backend/endpoints/sockets/scan_platform_identification.py", "docs/BACKEND_ARCHITECTURE.md"]
key-decisions:
  - "Use a complete mapping-relative source key for catalog identity and retain exact one-to-one rescans."
  - "Reject overlapping or unresolvable potential owners before publishing a candidate."
  - "Revalidate candidate evidence and decision watermark within the existing write fence."
  - "Do not perform missing-ROM reconciliation or retire collection parents from this inventory."
completed: 2026-12-30
---

# Phase 93 Plan 04: Inventory-bound scan execution

Mapped scan execution consumes the same actor- and mapping-bound inventory candidates used by the review integration, preserves complete relative source identities, and revalidates source evidence and catalog ownership before protected game writes.

## Implementation

- Quick and other mapped scans prepare or reuse a completed inventory generation. Selected files resolve to an exact candidate or a uniquely verified descriptor group; preview-token acceptance checks the same binding and scope.
- Logical source keys distinguish equal names in different directories. Migration 0203 replaces the former platform/name uniqueness constraint; SQLite upgrade and guarded downgrade were exercised in isolation.
- Candidate and publication paths retain complete mapping-relative names. Confirmed descriptor groups stay together; region tags continue to come from the file evidence rather than parent names.
- Paged conflict checks protect old collection parents, nested descendants and associated files. Exact, uniquely proven one-to-one rescans retain their existing ROM identity; unrelated orphan paths do not block an independent mapping.
- Candidate batches persist cursors after completion. Recovery checks the recorded inventory generation and revalidates completed game owners; new completion records retain counters and PC retry hints. Media-only and retry paths use the same game fence.
- Missing-ROM reconciliation and legacy automatic rebinding remain suppressed for inventory-backed scans. Existing collection promotion remains blocked pending the separately planned reversible correction workflow.
- Architecture documentation records these contracts and their limits. The scan-specific review UI and its story remain Plan 05 work.

## Checks performed

- `PYTHONPYCACHEPREFIX="$TMPDIR/pycache" .venv/bin/python -m compileall -q backend/handler backend/models backend/endpoints` and `git diff --check`: passed. Targeted Trunk checks passed for the modified code at the corresponding commits.
- `$TMPDIR/inventory_full_probe.py`: real isolated SQLite inventory continuation, candidate adapter, catalog overlap query and source revalidation produced four distinct GB paths; modifying a fixture was rejected. The actual `_identify_rom` entrypoint and metadata-context preparation received each identity with provider, learning resolver and catalog mutations doubled. A real SQLite root CUE/BIN inventory resolved the selected BIN to its one descriptor group. Mapping and file capabilities were local doubles; no NAS, provider or community export was used.
- `$TMPDIR/offline_worker_probe.py`: actual operation worker with doubled repository, inventory and scanner processed two pages, carried the media-only flag, resumed a stored cursor and dispatched a selected retry. This is not a live database, crash, provider or media-publication proof.
- Other isolated probes covered SQLite source-key migration and guarded downgrade, exact 1:1 rescan versus parent overlap, unrelated orphan versus orphan-owned overlapping file, 2,300 paged candidate records, a 132-row revalidation page boundary, selected group members, and mocked retry/counter recovery.
- No new permanent tests, suites, browser checks, NAS scans, provider calls, load runs or production actions were performed.

## Remaining boundaries and deviations

- The human Dev UAT, real GB NAS sample, real multidisc game, actual provider effects and full cross-wave regression remain unverified and belong to the subsequent acceptance flow.
- Existing inventories may revisit the full scope for freshness. Candidate and ownership queries are paginated, but checking a very large single game or catalog remains synchronous and can hold a long transaction; no scale or latency claim is made.
- Inventory scope, review display and human decisions are completed by Plan 05. Multi-file/archive cases without sufficient grouping evidence remain conservative and may require review. Historical retry results without this version's retry marker cannot restore the earlier automatic retry hint.
- A read-only NAS cannot provide an atomic source snapshot; changes after the last evidence check remain a residual race. A crash before a per-game result checkpoint may repeat that game's in-flight work.
- The review findings fixed by `45141919e` and `f97f25b07` were committed directly during the active executor; their mandated `gsd-quick` record was not created by this executor and must be handled honestly by the orchestrator.

## Commits

Plan implementation commits include `644de7225`, `0e44f4a53`, `ffca96008`, `7d7cd2ff4`, `afbcd3428`, `bf1a58ed9`, `b170680e8`, `5a31c1d05`, `d35c87ed0`, `2b0ab5c26`, `45141919e`, `7bf8ddb65`, `454f41870`, `f97f25b07`, `124134b0c` and `33b9560c4`. Independent inventory review fixes `98359b54a` and `be3695f73` are recorded by their own Quick workflows.

## Self-Check: PASSED

Referenced core files and listed implementation commits exist. The orchestrator owns the wave report, Storybook counter and shared state updates.
