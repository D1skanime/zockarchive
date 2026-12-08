---
id: 261208-khy
title: Soften rotating game background cross-fade
status: in_progress
---

# Soften rotating game background cross-fade

## Finding

The shared A/B renderer starts its 700ms opacity transition as soon as the
inactive layer receives a new URL. It does not wait for the target image to
decode, so an uncached image can become visible late in the transition and read
as a hard change.

## Implementation

1. Keep the active background visible while the requested image is preloaded
   and decoded. Ignore stale requests and keep the old image on a load failure.
2. Write a ready URL to the inactive A/B layer, wait for that DOM update, then
   switch the active layer on the next animation frame.
3. Extend the shared opacity cross-fade to 1.8 seconds with the existing soft
   easing. Do not change the 10-second rotation interval, bounded Hero geometry,
   masks, or fallback policy.
4. Update the background architecture description and record the focused static
   verification. Root performs the authenticated visual UAT.

## Verification boundary

No new tests or test suite before live UAT. Run typecheck, production build,
and diff validation only. The authenticated browser session remains with Root.
