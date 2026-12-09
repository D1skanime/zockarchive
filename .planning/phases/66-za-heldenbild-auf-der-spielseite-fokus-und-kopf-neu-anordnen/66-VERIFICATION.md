---
phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen
verified: 2026-12-09T00:00:00Z
status: passed
score: 14/14 technical must-haves verified
overrides_applied: 0
human_verification:
  - test: "Run the documented desktop and mobile browser UAT for games 22, 24, 25, and 1."
    expected: "The approved Hero composition, readable controls, no bands/seams, focus persistence, and non-regression pairs are visually confirmed."
    why_human: "Actual artwork composition, responsive paint, and authenticated media mutations cannot be proven by static inspection."
---

# Phase 66: Hero focus and Game Details head verification

**Phase goal:** Preserve each owned Hero artwork's composition with a durable per-medium focus point, while restoring a readable, responsive Game Details head with the cover/support rail on the left and tabs/content on the right.

**Verification scope:** Static, goal-backward review of the committed Phase 66 implementation and its two documented review repairs. No browser, test suite, Docker, database, provider, migration execution, or external service was used.

## Goal achievement

| Decision | Status | Code evidence |
| --- | --- | --- |
| D-01 Measured, bounded Hero stage | VERIFIED | `useHeroStageGeometry.ts` derives dimensions from intrinsic aspect ratio, caps to `45dvh`, reserves 250px for first-screen content, and constrains stage width; `GameHeroBanner.vue` renders an `object-fit: contain` stage plus blurred continuation. |
| D-02 Durable focus and defaults | VERIFIED | `RomOwnedMedia` owns nullable `focus_x/focus_y`; `GameHeroBanner.vue` resolves a complete stored pair or `50% 30%` for both image and WebM. |
| D-03 First-screen vertical bound | VERIFIED | The shared geometry limits height by both the viewport cap and first-screen reservation instead of expanding to a viewport-height Hero. |
| D-04 One dominant Hero and bounded page art | VERIFIED | `GameHeroBanner.vue` supplies the sole sharp stage with blurred side fill; `useGameDetailsBackground.ts`, `BackgroundArt.vue`, and `global.css` begin the shared selected-art renderer at the measured lower grid boundary. |
| D-05 Local contrast and glass navigation | VERIFIED | `GameHeader.vue` uses one oversized blurred radial pseudo-element rather than a header box; `AppNav.vue` uses an opacity-controlled translucent glass pseudo-element, not a full-width dark band. |
| D-06 Shared 270px cover and projection | VERIFIED | `tokens/index.ts` defines `detailCoverWidth: "270px"` and `heroStageCoverProjection: "170px"`; `GameHeroHead.vue` uses the shared cover token in both Hero and no-Hero composition. |
| D-07 Desktop rails and mobile stack | VERIFIED | `GameDetails.vue` composes `GameDetailSupportColumn` and the tab/panel right column in one desktop grid; CSS switches to document-flow stacking at `sm-and-down`. |
| D-08 Controls leave the Hero | VERIFIED | `GameDetailTabRow.vue` owns `PrevNextNav`; `GameDetailSupportColumn.vue` owns metrics, HLTB and related games. The narrow-desktop neighbour labels collapse through the existing breakpoint selector. |
| D-09 Remove the actual seam boundary | VERIFIED | `gameDetails.css` has no former Hero lower-gradient/negative-overlap owner. The sole page-art boundary is measured from `lowerElement`, and global bounded art is masked only at that explicit boundary. |
| D-10 Focus persistence, API, migration, generated contract | VERIFIED | Additive reversible `0160_add_owned_media_focus.py`, complete-pair schema validation, `ROMS_WRITE` protected `PUT /{id}/media/hero/focus`, locked same-ROM active-Hero lookup, generated request/model exports, and typed adapter all agree on the nullable pair. |
| D-11 Permission-gated focus editor and reset | VERIFIED | `HeroSubtab.vue` renders the editor only under reactive `useCan("rom.edit", { kind: "rom", id })`; `HeroFocusPreview.vue` handles contained-media pointer mapping, marker, X/Y controls, Save, Reset, keyboard and explicit D-pad adjustments; `useHeroMedia.ts` uses the existing canonical-refresh mutation context. |
| D-12 Components, tokens, decomposition, documentation | VERIFIED | New visible controls use `@v2/lib`, semantic tokens and feature-composite ownership. Inspected handwritten product files are at most 434 lines. Backend and frontend architecture documents describe the new API, stage, rails, background boundary and mobile contract. |
| D-13 Scope safety | VERIFIED | Phase commits and summaries contain no library media/data, `.env`, provider, Docker, deployment, merge, or push changes. The current worktree contains only Phase 66 planning state changes. |
| D-14 Pre-UAT policy | VERIFIED | Five plan summaries and both quick summaries record static-only evidence; no tests or Stories were added by Phase 66. The final plan records targeted typecheck, locale checks, Trunk and build as already completed static checks. |

**Technical score:** 14/14 decisions verified.

## Required artifacts and wiring

| Artifact | Status | Evidence |
| --- | --- | --- |
| `backend/alembic/versions/0160_add_owned_media_focus.py` | VERIFIED | Adds only nullable focus columns and drops only those columns on downgrade, chained from `0157_add_owned_media_hero`. |
| `backend/endpoints/responses/rom_media.py` | VERIFIED | Serializes optional fields and rejects half-null or out-of-range write pairs. |
| `backend/endpoints/roms/media.py` | VERIFIED | Protected focus route delegates to the existing database handler and returns canonical detailed ROM data. |
| `backend/handler/database/roms_media_placements.py` | VERIFIED | Locks ROM/version, limits candidate to owned active Hero, writes/clears both coordinates, advances ROM version. |
| `frontend/src/__generated__/models/{OwnedHeroFocusRequest,RomOwnedMediaSchema}.ts` | VERIFIED | Exports the nullable focus pair in the backend-owned generated contract. |
| `frontend/src/v2/data/adapters/legacy/services/api/rom.ts` | VERIFIED | Builds the generated request and PUTs to `/roms/{id}/media/hero/focus`. |
| `HeroFocusPreview.vue` / `HeroSubtab.vue` / `useHeroMedia.ts` | VERIFIED | Editor is wired per active Hero, guarded in the parent, and mutation completion refreshes canonical ROM state through `useOwnedMediaMutation`. |
| `useHeroStageGeometry.ts` / `GameHeroBanner.vue` / `GameHeroHead.vue` | VERIFIED | Intrinsic image/video dimensions flow to reactive geometry and then to the stage CSS variables, cover projection, and focus-aware renderer. |
| `GameDetails.vue` / `GameDetailSupportColumn.vue` / `GameDetailTabRow.vue` | VERIFIED | The support rail and the right-side tab/panel are rendered in distinct columns; route scrolling uses `window` and PDF remains separately gated. |
| `useGameDetailsBackground.ts` / `BackgroundArt.vue` | VERIFIED | The measured lower element drives the globally rendered page-art start, so Hero and selected background do not share a canvas. |
| `docs/BACKEND_ARCHITECTURE.md`, `docs/FRONTEND_ARCHITECTURE.md`, `66-UAT.md` | VERIFIED | Persistence/API, presentation architecture, and a German UAT guide are current. |

## Key-link and data-flow trace

| From | To | Result |
| --- | --- | --- |
| Focus editor | `useHeroMedia.saveFocus/resetFocus` | WIRED, emits exact medium ID and complete pair/null pair. |
| `useHeroMedia` | typed ROM API | WIRED, invokes `setOwnedHeroFocus` inside canonical mutation refresh/concurrency handling. |
| Typed ROM API | protected backend route | WIRED, generated `OwnedHeroFocusRequest` is PUT to the focused endpoint. |
| Backend route | locked persistence handler | WIRED, `Scope.ROMS_WRITE`, visible-ROM check, expected version, same-ROM active-Hero lookup and canonical response are all present. |
| Stored media focus | Hero renderer | FLOWING, `currentRom.owned_media` selects the active owned Hero and feeds `object-position` for image and WebM. |
| Measured Hero stage | Game Details layout | FLOWING, load/metadata dimensions emit to the geometry composable, which supplies stage and cover-projection custom properties consumed by the head CSS. |
| Lower detail grid | shared background renderer | FLOWING, `ResizeObserver`/scroll measurement writes `backgroundArtStart`, which `BackgroundArt` consumes to bound its render area. |

## Static checks and quality gates

- Current `git diff --check` passed.
- Current `git status --short` contains only the expected Phase 66 planning-state updates before this verification artifact is staged.
- Phase directory contains exactly 5 plans and 5 summaries, below the 8-plan limit, plus context, research, plan checks/reviews and UAT guide.
- `.planning/ki-run/261209-ffff.json` maps this job to this exact phase directory.
- `66-REVIEW.md` found CR-01 and CR-02; quick records `261209-gk0` and `261209-gtm` show the actual source repairs. `66-REVIEW-FINAL.md` statically rechecked the repaired gamepad path. This verifier independently confirmed the window scroll owner and D-pad listener in current sources.
- No unreferenced `TBD`, `FIXME`, or `XXX` marker was introduced in the Phase 66-owned code paths. Existing unrelated markers in legacy Game Details surfaces are outside the Phase 66 diff.

## Requirements coverage

| Requirement | Status | Evidence |
| --- | --- | --- |
| `CONTEXT-66` | TECHNICALLY SATISFIED | All D-01 through D-14 contracts have code or documentation evidence above. Visual acceptance is deliberately deferred to the documented human UAT, not claimed here. |

## Human browser UAT still required

The technical verification is passed, but it does not replace the required human visual and authenticated-flow acceptance.

1. At 1366, 1920, 2560 and 3440 widths, inspect games 22, 24 and 25 against the approved design for full-enough composition, readable title/actions, normal 270px cover, no seam, no band, and tabs plus overview start in the first viewport at 1366x768 and 1920x1080.
2. In Media > Heroes with edit rights, set a focus by pointer and by X/Y controls, Save, reload, switch active Heroes, and Reset. Confirm the stored marker and renderer use the same per-medium point.
3. At 390px, verify Hero, focus controls and normal game actions are reachable without clipping, including WebM when available.
4. Capture the main-versus-branch image pairs listed under `Nur umgestellt, muss aussehen wie vorher` in `66-UAT.md` for media management, tabs/routes and metric/status controls.

## Verification conclusion

The static implementation meets the Phase 66 technical contract. Browser UAT remains an explicit acceptance gate for visual fidelity, real media rendering and authenticated interaction; no browser result is asserted by this report.

_Verifier: gsd-verifier_
