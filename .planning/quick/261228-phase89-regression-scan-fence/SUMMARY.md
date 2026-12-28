---
status: complete
type: quick
task: "Repair Phase 89 regression test seams without weakening lock coverage"
---

# Summary

The cross-process scan-read regression test now instruments the real lazy
`scan_write_fence` import boundary instead of a removed decorator attribute.
It still proves that the owned-writer domain is requested before the fenced
database slot. The accepted Phase 89 test now uses explicit dynamic imports,
so it no longer suppresses import-order lint diagnostics.

Verification ran only the affected tests. The isolated MariaDB Phase 34 run
passed the single scan-read test with confirmed resource cleanup, and the
Phase 89 host-only file passed 4 tests with 4 subtests. Scoped Trunk and
whitespace validation passed. No full suite, provider, NAS, deployment, merge,
push, or release action ran.
