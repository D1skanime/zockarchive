---
quick_id: 261208-n00
title: Extract MatchRom dialog source filtering
status: complete
---

# Quick task plan

Reduce `MatchRomDialog.vue` below the 450-line production limit without
changing the Match ROM interaction contract.

## Tasks

1. Extract availability-aware provider filtering into a composable that keeps
   every filter, including SteamGridDB, and result filtering behavior intact.
2. Extract the dialog toolbar and its styles into focused presentation modules.
3. Run frontend typecheck, production build, and scoped Trunk. Do not add or
   execute tests before live UAT.
