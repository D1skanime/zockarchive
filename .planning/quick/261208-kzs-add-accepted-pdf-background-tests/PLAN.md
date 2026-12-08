---
id: 261208-kzs
title: Add accepted PDF and background logic tests
status: in_progress
---

# Add accepted PDF and background logic tests

## Scope

The human approved the current product behavior. Add only focused tests for
the accepted logic, without product-code changes, click simulation, snapshots,
or a complete suite.

## Steps

1. Test the PDF ready lifecycle directly: an incomplete `after-created`
   application must not fail, `pages-rendered` binds the real event bus and
   scroll container, and cleanup removes that binding.
2. Test the focused gamepad zoom handler directly, including disabled native
   controls and its inactive-context guard.
3. Preserve the existing direct background-rotation behavior tests and run
   only them plus the new PDF composable test.
4. Record the targeted verification and commit test and planning artifacts.
