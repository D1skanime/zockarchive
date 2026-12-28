---
quick_id: 261227-s60
status: complete
completed: 2026-12-27
commit: 04d0c36b2
files_modified:
  - backend/tools/phase89_learning_service_profile.py
  - docs/analysis/learning-service-profile.md
  - docs/analysis/learning-resolver-cache-contract.md
  - docs/analysis/learning-phase89-uat-handoff.md
verification:
  - Python compilation with an external temporary bytecode cache
  - Scoped Trunk format and check
  - Diff whitespace check
---

# Repair Phase 89 service-profile baseline and resolver-cache telemetry

The supplied Phase 89 profiler now imports a separately supplied,
revision-validated resolver checkout, allowing immutable main to be measured
without adding the tool to main or changing the shared checkout.

## Delivered

- Added required `--source-checkout` and `--source-revision` inputs. The tool
  verifies that the selected checkout's HEAD is the requested commit before any
  `handler` import and records only the resolved revision in its report.
- Uses `ScanDecisionResolver.cache_metrics()` directly when the selected source
  supports it, preserving separate `decisions` and `query_variants` reports.
- Replaces only legacy main's in-process plain dictionaries with a bounded,
  recursive-accounting telemetry adapter. Its report is explicitly labeled
  `main_compatibility_adapter`, never native bounded-cache instrumentation.
- Removed Redis global keyspace and shallow cache-size substitutes from the
  process-cache report. Queue observations remain separate.
- Repaired the service-profile, cache-contract, and Root UAT handoffs with the
  supplied-tool baseline command and the native-versus-compatibility evidence
  boundary.

## Verification

- `PYTHONPYCACHEPREFIX=<temporary directory> uv run python -m compileall backend/tools/phase89_learning_service_profile.py` passed. The newly created temporary bytecode directory was removed.
- Scoped `trunk fmt` and `trunk check` passed for the profiler and all changed
  Markdown files.
- `git diff --check` passed.
- Static inspection confirms native `cache_metrics()` is used where available,
  reports separate decision/query-variant objects, and no Redis
  `keyspace_hits`, `keyspace_misses`, `evicted_keys`, or shallow cache-total
  fallback remains.

## Evidence boundary

No profiler run, test, browser, provider, NAS, database/cache service, queue,
or deployment action occurred. The four 100k/500k service observations remain
Root-owned open proof requiring an approved disposable harness.

## State update

The quick plan did not request a Project State Quick Tasks table update.

## Self-Check: PASSED

All five declared artifacts exist. Commits `04d0c36b2` and `711eb9cce` are
present in the repository history.
