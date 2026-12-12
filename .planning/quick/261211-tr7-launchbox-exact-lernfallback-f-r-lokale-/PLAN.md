---
quick_id: 261211-tr7
status: in_progress
---

# Quick Task 261211-tr7: LaunchBox exact-learning local fallback

## Objective

Preserve the existing filename-based local LaunchBox XML search when a learned
exact ID cannot be resolved through the remote cache.

## Tasks

1. Remove the early no-match return after an invalid LaunchBox learned-ID
   lookup so control reaches the established ordinary provider search.
2. Confirm from the handler contracts that `get_rom_by_id` is remote-only and
   `get_rom` performs the local XML lookup. Inspect the changed flow without
   adding tests or running a suite.
3. Inspect the corrected path in the retained UAT environment without external
   provider traffic, subject to the project browser-access rule.

## Verification

- Scoped Python compilation and lint for the changed module.
- Static review confirms a failed learned remote lookup reaches `get_rom`.
