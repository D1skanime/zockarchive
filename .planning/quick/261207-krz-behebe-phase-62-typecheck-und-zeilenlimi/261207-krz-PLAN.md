---
quick_id: 261207-krz
description: "Fix Phase 62 typecheck and code-size gate findings without tests"
status: in_progress
---

# Quick Task Plan

1. Correct HeroSubtab's async refresh callback and explicit Ref access so the
   generated template types match the shared mutation contract.
2. Keep touched legacy files no larger than their pre-Phase-62 line counts by
   extracting or compacting only the new additions, without changing behavior.
3. Run the targeted frontend typecheck and scoped Trunk check. Do not add or
   run tests before human UAT.
