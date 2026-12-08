---
id: 261208-khy
title: Soften rotating game background cross-fade
status: complete
date: 2026-12-08
---

# Soften rotating game background cross-fade

## Implementation

- The shared A/B renderer now preloads and decodes an image before it writes
  that URL to the inactive layer. The active artwork remains visible until the
  ready layer is committed on the next animation frame.
- A request sequence rejects obsolete loads and a failed target leaves the
  visible image unchanged. The ten-second game-background rotation interval is
  unchanged.
- The opacity transition now takes 1.8 seconds with the existing soft easing.
  Bounded Hero geometry, the approved spatial Hero transition, fallback policy,
  and reduced-motion behavior are unchanged.

## Verification

- `npm run typecheck` completed successfully.
- `npm run build` completed successfully after one transient PWA precache
  post-processing failure. The successful run generated the service worker and
  precache.
- `git diff --check` completed successfully. No tests or test suite ran before
  live UAT.

## UAT boundary

The authenticated application browser remains available only to Root. Root must
observe multiple complete transitions with and without a Hero on desktop and
mobile, including a deliberately slow target-image load and rapid background
selection changes.
