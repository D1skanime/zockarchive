---
quick_id: 261201-c6c
status: complete
---

# Repair Quality Gate line limits

## Cause

The selected-owned-cover scan repair grew `responses/rom.py` to 1178 lines
and `ScanPlatformRow.vue` to 465 lines. The other four reported files were
explicitly unchanged inherited baselines and are not altered by this quick fix.

## Plan

1. Split ROM response request, shared type, media, common schema, and detailed
   projection responsibilities behind the existing `responses.rom` facade.
2. Extract Scan-result cover state into a composable that continues to reuse
   the canonical cover resolver.
3. Check sizes, syntax/type/build checks, documentation, and commit without
   adding or weakening tests.
