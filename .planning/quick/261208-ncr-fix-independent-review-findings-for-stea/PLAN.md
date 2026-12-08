---
quick_id: 261208-ncr
title: Fix independent review findings for SteamGridDB match preservation and LaunchBox Banner cache projection
status: complete
---

# Plan

1. Preserve the complete existing classic match payload whenever the selected
   candidate has a native SteamGridDB ID, including candidates without a cover.
2. Include the SteamGridDB game name in successful ID lookups so the existing
   search response schema can serialize every independently returned result.
3. Include LaunchBox `Banner` in the existing local-media category inventory,
   and align the backend architecture description with remote and local Banner
   projection.
4. Run only static type/build/lint verification permitted before live UAT. Do
   not add tests or start test suites.
