---
quick_id: 261216-l7t
job_id: 261214-67de
status: complete
date: 2026-12-16
---

# Accepted standard-download behavior tests

1. Extend only direct unit tests for the accepted native retry flow: it must
   claim the public order entry before the browser handoff and propagate a
   stale manifest error to the overview.
2. Extend only the direct download-order store test for clearing the global
   overview, preserving the existing persistent server reload contract.
3. Run the two touched frontend test files, TypeScript checking, and a scoped
   Trunk check. Do not run a browser test, snapshot test, full suite, or change
   product code.
