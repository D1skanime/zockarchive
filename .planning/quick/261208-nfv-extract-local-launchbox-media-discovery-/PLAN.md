---
quick_id: 261208-nfv
title: Extract local LaunchBox media discovery to satisfy the production line limit
status: complete
---

# Plan

1. Extract the coherent local and remote LaunchBox image discovery helpers from
   the metadata builder into a focused module, preserving its existing import
   facade for handler callers.
2. Keep the local `Banner` category in the extracted inventory so Hero media
   remains available from a mirrored LaunchBox catalog.
3. Verify the affected backend modules with scoped Trunk and syntax checks only.
   Do not add tests or start test suites before live UAT.
