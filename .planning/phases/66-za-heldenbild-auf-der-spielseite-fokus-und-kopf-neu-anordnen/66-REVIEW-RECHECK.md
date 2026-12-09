---
phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen
reviewed: 2026-12-09T00:00:00Z
scope: quick commit ddd9b7bec
source_review: 66-REVIEW.md
status: issues_found
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
---

# Phase 66: Review Recheck

## Result

CR-01 passes. CR-02 remains a blocker for gamepad input.

## CR-01: Detail scroll ownership

**PASS.** `GameDetails.vue` now passes `window` as the non-PDF owner to
`useRightStickScroll` (lines 58-63), and the route-update hook resets that
same document viewport (lines 78-81). `useRightStickScroll` accepts an
`HTMLElement` or `Window` and invokes `Window.scrollBy` for the latter. The
PDF viewer continues to pass its independent document container while it is
active, and the page adapter is disabled through `pdfDocumentActive`.

## CR-02: Universal Hero focus editing

Keyboard editing passes: the two native range controls can change X and Y,
the marker is bound to those local values, and the explicit save action emits
the selected pair. Pointer editing also uses the same `setFocus` clamp path
before save. Reset retains the existing `null/null` mutation path. No tests or
Stories were added by the quick commit.

### CR-02-R: Gamepad cannot modify a native range input

**Classification:** BLOCKER

**Files:** `frontend/src/v2/components/GameDetails/HeroFocusPreview.vue:131-160`, `frontend/src/v2/composables/useGamepad/index.ts:115-125, 276-290, 305-321`

**Issue:** The focus sliders have no gamepad-specific value-changing handler.
The global gamepad adapter reacts to D-pad and left-stick directions solely by
dispatching constructed `KeyboardEvent` objects. Browsers do not run the
native default action of a range input for untrusted, script-created keyboard
events, so a focused `ZASlider` does not change `focusX` or `focusY` when a
controller direction is pressed. The explicit Save button can only persist the
unchanged value. This leaves the required gamepad path from CR-02 unresolved.

**Fix:** Add a scoped, focused-slider gamepad handler that mutates the selected
axis by its step through `setFocus`, or extend the slider/input abstraction so
it explicitly handles the project gamepad event and emits `update:modelValue`.
Keep that mutation routed through `setFocus` before the existing Save action.

## Scope checks

- No product tests or Storybook stories were introduced by `ddd9b7bec`.
- No source files outside the three intended product files were changed.
- This was a static review only. No browser, Docker, provider, or test command
  was run.
