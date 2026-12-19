---
status: in_progress
job_id: "261218-2915"
---

# Split oversized ROM API and FilesTab modules

## Cause

The Phase 77 additions extended already oversized files beyond the repository's
450-line quality limit: `rom.ts` is 1041 lines and `FilesTab.vue` is 523 lines.

## Plan

1. Extract coherent ROM API domains behind the existing public facade so current
   import paths and request contracts remain stable.
2. Move FilesTab category, navigation, and manual-assignment state into a typed
   feature composable while keeping rendering in the component.
3. Verify only line counts, typecheck/build/static checks and staged diff. Do
   not add, edit, or run tests before UAT.
