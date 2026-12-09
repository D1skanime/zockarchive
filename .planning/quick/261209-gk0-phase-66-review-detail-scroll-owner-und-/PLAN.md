---
quick_id: 261209-gk0
title: Restore detail scroll ownership and universal Hero focus editing
status: in_progress
source: .planning/phases/66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen/66-REVIEW.md
---

# Quick task plan

Correct exactly the two Phase 66 review blockers. Do not add tests, stories,
browser harnesses, Docker resources, provider calls, or test-suite runs.

## Tasks

1. Restore the Game Details document scroll owner in
   `frontend/src/v2/views/GameDetails.vue` and
   `frontend/src/v2/composables/useRightStickScroll/index.ts`. Make the actual
   page/document scroll target explicit for the right-stick adapter while a
   non-PDF tab is active, and reset that same target to its top whenever
   previous/next route navigation changes the ROM. Keep the PDF document's
   independent focus/scroll exclusion intact; do not reintroduce a competing
   nested panel scroller. Acceptance: long desktop detail tabs respond to the
   right stick, and a previous/next ROM navigation starts at the document top.

2. Make `frontend/src/v2/components/GameDetails/HeroFocusPreview.vue` fully
   keyboard- and gamepad-operable by adding local, clamped X/Y percentage
   controls with visible marker preview and a deliberate save action. Retain
   pointer selection as a convenience, but make it update the same focus pair
   and send both input paths through the existing `save(mediaId, focusX,
   focusY)` mutation; retain Reset as the existing `null/null` path. Use the
   existing `ZASlider` primitive and current localized focus text rather than
   creating a parallel input component or hard-coded color/style values.
   Acceptance: keyboard and gamepad users can choose both axes, see the marker
   move, save the chosen pair, and reset to the default fallback.

## Allowed verification after implementation

Only inspect the intended diff and run targeted frontend typecheck, lint, or
build commands if needed. Do not run tests before live UAT.
