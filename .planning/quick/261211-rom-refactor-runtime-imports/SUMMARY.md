---
quick_id: 261211-rom-refactor-runtime-imports
title: Repair runtime imports after ROM refactor
status: complete
date: 2026-12-11
---

# Repair runtime imports after ROM refactor

## Result

- Restored the explicit `_range_bounds` import from the focused `files` module
  for the ROM content handler. The private name is intentionally excluded from
  the existing wildcard import.
- Restored the explicit `_create_metadata_id_case` import from `roms_shared`
  for the grouped-list query branch. The helper remains owned by its shared
  query module.
- No library, media, scan, provider, migration, or authentication state was
  changed.

## Verification

- The running Dev API is reachable through `http://127.0.0.1:3100/api/heartbeat`.
- The protected HTTP paths correctly return `401` without an authenticated
  session, before their business handlers. A focused backend runtime probe
  loaded the application, resolved the Range helper for the reported 33-byte
  file bounds, and constructed the reported grouped platform query including
  its metadata-ID grouping branch.
- `uv run python -m compileall` passed for both changed modules.
- Targeted `trunk check` passed for both changed modules.
- No test suite or new test was run. Browser UAT remains with the human under
  the project browser rule.
