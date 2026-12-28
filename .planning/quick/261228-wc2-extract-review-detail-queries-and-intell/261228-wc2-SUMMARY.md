---
phase: quick
plan: 261228-wc2
completed: 2026-12-28
---

# File-size gate repair

Separated bounded detail/history reads from queue listing while retaining the shared visibility predicates and endpoint behavior. Extracted the Intelligence route and moved its shared component resolver to the route registry. Updated architecture notes.

The reported backend file now has 253 lines and the central frontend router 445, both below the 450-line limit. Scoped Trunk checks, frontend typecheck and production build, Python compilation, and `git diff --check` passed. The build emitted CSS, dependency and chunk-size warnings. No tests or browser checks were run, as required before live UAT.
