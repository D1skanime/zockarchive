---
phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen
reviewed: 2026-12-09T00:00:00Z
depth: deep
files_reviewed: 45
files_reviewed_list:
  - backend/alembic/versions/0160_add_owned_media_focus.py
  - backend/endpoints/responses/rom.py
  - backend/endpoints/responses/rom_media.py
  - backend/endpoints/roms/media.py
  - backend/handler/database/roms_media_placements.py
  - backend/models/rom/_owned_media.py
  - docs/BACKEND_ARCHITECTURE.md
  - docs/FRONTEND_ARCHITECTURE.md
  - frontend/src/__generated__/index.ts
  - frontend/src/__generated__/models/OwnedHeroFocusRequest.ts
  - frontend/src/__generated__/models/RomOwnedMediaSchema.ts
  - frontend/src/locales/bg_BG/rom.json
  - frontend/src/locales/cs_CZ/rom.json
  - frontend/src/locales/de_DE/rom.json
  - frontend/src/locales/en_GB/rom.json
  - frontend/src/locales/en_US/rom.json
  - frontend/src/locales/es_ES/rom.json
  - frontend/src/locales/fr_FR/rom.json
  - frontend/src/locales/hu_HU/rom.json
  - frontend/src/locales/it_IT/rom.json
  - frontend/src/locales/ja_JP/rom.json
  - frontend/src/locales/ko_KR/rom.json
  - frontend/src/locales/pl_PL/rom.json
  - frontend/src/locales/pt_BR/rom.json
  - frontend/src/locales/ro_RO/rom.json
  - frontend/src/locales/ru_RU/rom.json
  - frontend/src/locales/tr_TR/rom.json
  - frontend/src/locales/zh_CN/rom.json
  - frontend/src/locales/zh_TW/rom.json
  - frontend/src/v2/components/AppShell/AppNav.vue
  - frontend/src/v2/components/GameDetails/GameDetailSupportColumn.vue
  - frontend/src/v2/components/GameDetails/GameDetailTabRow.vue
  - frontend/src/v2/components/GameDetails/GameHeader.vue
  - frontend/src/v2/components/GameDetails/GameHeroBanner.vue
  - frontend/src/v2/components/GameDetails/GameHeroHead.vue
  - frontend/src/v2/components/GameDetails/HeroFocusPreview.vue
  - frontend/src/v2/components/GameDetails/HeroSubtab.vue
  - frontend/src/v2/components/GameDetails/useGameDetailsBackground.ts
  - frontend/src/v2/components/GameDetails/useHeroMedia.ts
  - frontend/src/v2/components/GameDetails/useHeroStageGeometry.ts
  - frontend/src/v2/data/adapters/legacy/services/api/rom.ts
  - frontend/src/v2/styles/tokens.css
  - frontend/src/v2/tokens/index.ts
  - frontend/src/v2/views/GameDetails.vue
  - frontend/src/v2/views/gameDetails.css
findings:
  critical: 2
  warning: 0
  info: 0
  total: 2
status: issues_found
---

# Phase 66: Code Review Report

**Reviewed:** 2026-12-09T00:00:00Z
**Depth:** deep
**Files Reviewed:** 45
**Status:** issues_found

## Summary

The review traced the owned-Hero focus mutation from generated client contract through route authorization, locked ROM ownership/version handling, persistence, and rendering. The API validates complete bounded coordinate pairs, scopes writes to `roms.write`, locks the requested ROM/version, and accepts only an active Hero owned by that ROM. The additive migration has a reverse path, and the generated request/response contracts match the nullable API representation.

The responsive Hero geometry, image/WebM rendering, page-art boundary, navigation glass, token changes, locale parity, and architecture documentation were also inspected. Two regressions in the new detail and focus UI prevent shipment: desktop detail content no longer has a scroll owner for the established gamepad/route navigation behavior, and non-pointer input cannot set a chosen focal point.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: The new layout removes the detail scroll target used by navigation and gamepad input

**File:** `frontend/src/v2/views/GameDetails.vue:62, 80, 367`

**Issue:** `panelEl` is still passed to `useRightStickScroll` and is still reset with `scrollTo()` when previous/next navigation changes the ROM. The phase changes `.r-v2-det__panel` from the fixed-height `overflow-y: auto` scroll container to a normal document-flow element, however. Its CSS now has no `height`, `max-height`, or `overflow-y` at `frontend/src/v2/views/gameDetails.css:54-61`. Consequently, assigning `scrollTop` from the right stick and calling `scrollTo({ top: 0 })` no longer moves the actual page. Long desktop tabs lose right-stick scrolling, and stepping to the next/previous game leaves the browser viewport at its old document position despite the code's stated reset contract.

**Fix:** Choose one scroll owner and update every related caller consistently. Either retain a bounded, scrollable panel and its former height/min-height contract, or make the page/document the explicit owner: replace the `panelEl` use with a window/document scrolling adapter, reset `window.scrollTo`, and ensure the right-stick composable can intentionally scroll that owner. Keep the PDF-specific scroll target separate.

### CR-02: Focal point selection cannot be performed with keyboard or gamepad input

**File:** `frontend/src/v2/components/GameDetails/HeroFocusPreview.vue:43-72, 83-90, 114-130`

**Issue:** The only arbitrary-position editor is a pointer-coordinate calculation in `savePointerFocus`. Keyboard or gamepad activation of the focus-preview button supplies no position within the media rectangle, so the bounds guard returns without emitting a save. The separate accessible button at lines 115-123 only writes the fixed default `50, 30`; it cannot set the focal point the user chose. This violates the v2 universal-input contract and leaves keyboard/gamepad users unable to use the requested focal-point editor.

**Fix:** Provide keyboard/gamepad-operable X and Y controls, for example tokenized accessible slider/spinbutton primitives with a visible marker preview and a save action. Keep the pointer path as a convenience, but route both paths through the same clamped focus-pair mutation and retain Reset for `null/null`.

---

_Reviewed: 2026-12-09T00:00:00Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: deep_
