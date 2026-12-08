---
quick_id: 261208-pbu
title: Fix UAT SteamGridDB candidate distinction and Hero action pointer reachability
status: complete
---

# Plan

1. Make each SteamGridDB candidate independently auditable in both match layouts
   by exposing its native ID and the canonical provider game URL, without
   inventing platform, edition, or release-year metadata.
2. Restore pointer reachability for the Game Details action area by correcting
   the Hero/lower-content stacking boundary without changing its dimensions or
   visual transition.
3. Record the LaunchBox Banner evidence requirement and verify only typecheck,
   build, scoped lint, and the existing browser session. Do not add tests or
   start test suites.
