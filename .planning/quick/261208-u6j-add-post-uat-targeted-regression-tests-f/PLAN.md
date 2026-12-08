---
quick_id: 261208-u6j
title: Add post-UAT targeted regression tests for approved Phase 64 behavior
status: in_progress
---

# Plan

1. Add direct frontend helper/composable contracts for explicit SteamGridDB
   selection, provider filtering, source links, and preservation of an existing
   classic match payload.
2. Add direct backend contracts for the LaunchBox Banner role mapping, local Banner
   inventory, and LaunchBox-only metadata saves with an unchanged cover URL.
3. Run only the new and directly affected test files, record the results in the
   Quick summary and state table, then commit test and planning changes only.
