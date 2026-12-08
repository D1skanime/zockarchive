---
quick_id: 261208-su7
title: Fix LaunchBox-only ID saves blocked by cover suppression
status: in_progress
---

# Plan

1. Trace the ROM edit cover path and make unchanged cover values inert during an
   ID-only metadata save. A genuinely changed cover remains subject to the existing
   suppression check and explicit cover-selection behavior.
2. Document the metadata-edit invariant, run only targeted static verification, and
   record the UAT handoff. No new tests or test suite run before live acceptance.
