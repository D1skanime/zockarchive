---
id: 261208-iv5
title: Fix bounded background overlay flow
status: in_progress
---

# Fix bounded background overlay flow

## Scope

Repair only the Root-observed shell regression where the bounded overlay
wrapper remained static, consumed lower-background height in document flow,
and displaced the complete Hero and tab content.

## Steps

1. Make the bounded overlay wrapper fixed and non-interactive, matching the
   shared fixed background renderer.
2. Keep its existing bounded top, height, mask, and A/B fade ownership.
3. Run frontend typecheck/build and record Root-only browser UAT limitations.

## Acceptance criteria

- The bounded overlay reserves no document-flow height and cannot block game
  actions.
- At the reported desktop geometry, Hero starts near y124, the lower backdrop
  starts near y404, and no spacer pushes tabs out of view.
