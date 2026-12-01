---
phase: 53
plan: 01
subsystem: archive utilities
tags: [backend, archive, compatibility, refactor]
requires: []
provides:
  - Compatibility facade for archive utilities with legacy monkeypatch seams
  - Focused classification, native-reader, command-member, and CHD modules
affects: [filesystem hashing, scan archive inventory, RetroAchievements hashing]
tech_stack:
  added: []
  patterns: [facade-injected command dependencies]
key_files:
  created:
    - backend/utils/archive_classification.py
    - backend/utils/archive_readers.py
    - backend/utils/archive_members.py
    - backend/utils/chd.py
  modified:
    - backend/utils/archives.py
decisions:
  - Keep utils.archives as the only public and monkeypatch-compatible archive entry point.
  - Resolve subprocess, logger, timeout, and streaming bindings from the facade at execution time.
metrics:
  tasks_completed: 2
  production_files: 5
  tests_run: 0
---

# Phase 53 Plan 01: Archive Compatibility Facade Summary

Archive mechanics are separated into focused modules while `utils.archives`
continues to own the legacy imports, patched command bindings, and exception
identity.

## Completed Work

- Recorded the pre-move caller, import, test, and monkeypatch baseline.
- Extracted MIME classification, native file readers, archive member commands,
  and CHD parsing into files below 450 physical lines.
- Kept command-backed leaves dependency-free at import time. The facade passes
  its current `subprocess`, `log`, `SEVEN_ZIP_TIMEOUT`, and
  `stream_extractor_until_idle` bindings for each execution.
- Preserved raw-file fallback, ordered lazy member streams, idle timeout,
  incomplete-inventory errors, cleanup, nested extraction, and RAR handling.

## Verification

- `cd backend && trunk check utils/archives.py utils/archive_classification.py utils/archive_readers.py utils/archive_members.py utils/chd.py`
- `wc -l` confirmed all changed production modules are below 450 physical lines.
- `git diff --check`

No tests, browser, screenshots, Docker, runtime environment, or temporary
environment command ran because the job's pre-UAT policy forbids them.

## Documentation

No architecture-document update was needed. The existing backend architecture
already specifies archive timeout and failure semantics, and this plan retains
that contract without changing an external workflow or ownership boundary.

## Deviations from Plan

None. Trunk applied mechanical formatting to newly created modules during the
explicitly permitted scoped static check.

## Self-Check: PASSED

All five production files and the evidence record exist. The scoped static
check completed without issues.
