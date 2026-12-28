---
status: complete
type: quick
task: "Add direct regression tests for accepted Phase 89 smoke contracts"
---

# Summary

The accepted smoke cases now have direct host-only regression coverage. The
tests observe exact, candidate, retracted, and miss decisions through the
profiler's repository boundary, reject an exact-link shortcut for the candidate
case, and verify that the 100k capacity gate provisions neither services nor a
workload when storage is insufficient.

Verification ran only the new test file:

`uv run --directory backend pytest tools/tests/test_phase89_accepted_contracts.py -q`

Result: 4 tests and 4 subtests passed. Scoped Trunk, Python compilation, and
whitespace validation also passed. No Docker, provider, NAS, browser, runtime,
deployment, merge, push, release, or full-suite action ran.
