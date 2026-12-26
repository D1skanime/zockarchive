---
title: "Tighten learned title-anchor typo matching"
status: in_progress
date: 2026-12-26
---

# Quick plan

1. Replace broad fuzzy token similarity with a bounded one-edit title-token
   comparison that retains ordinary spelling corrections and adjacent swaps.
2. Keep exact title-token anchors and all existing context, region, edition,
   serial, and provider boundaries unchanged.
3. Update the direct existing anchor contract for the Mario/Wario separation,
   run only its affected module and scoped static checks, then commit.
