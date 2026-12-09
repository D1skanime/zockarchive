# Phase 66: ZA: Heldenbild auf der Spielseite, Fokus und Kopf neu anordnen - Research

**Researched:** 2026-12-09
**Domain:** v2 game-detail composition and owned Hero-media persistence
**Confidence:** HIGH for the inspected code paths, MEDIUM for final visual constants that must follow the approved browser reference.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

### Hero stage geometry and contrast
- **D-01:** The render stage height is derived from the active asset aspect ratio,
  capped at 45% of viewport height, with a practical minimum. At the cap it
  stops widening and is centered, while a blurred low-opacity copy extends
  softly into the side space and downward into the page background.
- **D-02:** Hero media uses its durable focus point. Defaults are 50% horizontal
  and 30% vertical. Image and WebM use the same position contract.
- **D-03:** A Hero must never push the tabs and beginning of the overview below
  the first viewport at 1366x768 or 1920x1080. Narrow the stage before adding
  vertical height.
- **D-04:** The Hero is the only dominant head artwork. The selected page
  background is hidden or strongly subdued inside the stage and resumes below
  it at approximately 15% opacity with blur. Without a Hero it remains at
  approximately 30%, fading without a horizontal band.
- **D-05:** Replace stacked masks and rectangular backdrop layers with one local,
  soft radial contrast field behind title/logo, platform, and actions. Nav and
  account controls retain subtle translucent glass only, without a full-width
  dark strip or hard lower edge.

### Detail layout and controls
- **D-06:** Desktop cover width is a central token near 270px, identical with
  and without a Hero. With a Hero, its top projects 170px above the stage's
  lower boundary without covering tabs or text. Without a Hero it begins 24px
  beneath navigation and retains matching relative spacing.
- **D-07:** Desktop tabs, their separator, and panel remain in the right column,
  adjacent to the continuing left cover column. Ratings, play time, and related
  games belong in the left column below the cover. Mobile retains a logical
  stacked order.
- **D-08:** Previous/next navigation moves to the tab row. At tight desktop
  widths it may reduce to arrows rather than wrapping beneath tabs. Rating
  controls leave the Hero and share the left information column.
- **D-09:** The existing visible vertical seam must be removed at its real
  layout/background boundary, not concealed with a new opaque layer.

### Focus editing and persistence
- **D-10:** Add nullable percentage `focus_x` and `focus_y` to owned Hero media
  through an additive, downgrade-safe migration and API contract. It is reserved
  for future automatic focus detection but this phase does not implement that
  detection.
- **D-11:** Editors set focus by clicking the Hero preview in Media > Heroes;
  the marker is visible, values save immediately through the existing protected
  media mutation path, and Reset clears stored values to restore the default.
  Users without edit permission cannot mutate focus.

### Delivery limits
- **D-12:** Reuse v2 primitives, semantic tokens, existing owned-media lifecycle,
  permission controls, and generated backend contract. Split any touched
  production file that would otherwise exceed 450 lines.
- **D-13:** Do not download images, alter library data, call external metadata
  providers, touch `.env`, `Games`, `Media`, `romm_mock`, permanent Docker
  resources, Team4S, deployment, merge, or push.
- **D-14:** Before human acceptance, add no tests or Storybook stories and run no
  test suite. Required evidence is targeted typecheck, lint, and production
  build only. Browser validation belongs to the human UAT.

### the agent's Discretion
- Select the exact minimum stage height, token naming, migration placement, and
  existing v2 composition boundaries after inspecting active patterns, provided
  the locked geometry, focus defaults, and responsive acceptance constraints
  remain intact.

### Deferred Ideas (OUT OF SCOPE)
- Automatic focal-point detection is intentionally deferred; the nullable
  persisted fields reserve its future integration point.
- Tests and Storybook coverage for focus behavior and stage math wait for an
  explicit post-UAT instruction.
</user_constraints>

## Summary

The active Hero contract is already a narrow owned-media flow: `RomOwnedMedia` is returned inside `DetailedRomSchema`; `GameHeroBanner` finds the active, owned `hero` row and renders its protected content URL; `HeroSubtab` uses `useCan("rom.edit")`, `useHeroMedia`, and the shared optimistic/versioned mutation context. [VERIFIED: `backend/models/rom/_owned_media.py`, `backend/endpoints/roms/media.py`, `frontend/src/v2/components/GameDetails/{HeroSubtab.vue,useHeroMedia.ts,GameHeroBanner.vue}`]

The phase should extend that contract, not create a placement or client-only focus system. Add nullable percentages to the existing owned-media row, serialize them in `RomOwnedMediaSchema`, and expose one versioned `roms.write` mutation that validates the selected row belongs to the ROM, is an active Hero, and is only changed through the locked catalog handler. Clearing both values is the reset operation. [VERIFIED: `backend/handler/database/roms_media_placements.py`, `backend/endpoints/responses/rom_media.py`, `backend/endpoints/roms/media.py`]

The visual defect has four separate present causes: `GameHeroBanner` uses a two-axis alpha mask and `object-fit: cover`; `GameHeroHead` fixes the Hero to 300px and shrinks the cover to 180px; `gameDetails.css` adds Hero-only negative overlap and two lower gradients; and `GameHeader` adds an oversized blurred radial layer for no Hero plus a second Hero-local gradient. The global selected background is also actively kept while a Hero is visible by `useGameDetailsBackground`. The implementation must replace these layers with one stage renderer plus one local content-contrast field, rather than tune opacity on one layer and leave the others competing. [VERIFIED: `frontend/src/v2/components/GameDetails/{GameHeroBanner.vue,GameHeroHead.vue,GameHeader.vue,useGameDetailsBackground.ts}`, `frontend/src/v2/views/gameDetails.css`]

**Primary recommendation:** execute five plans in three waves: durable focus contract, Hero media editor, desktop detail composition, responsive/background integration, then documentation and permitted static verification.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|---|---|---|---|
| Persisted Hero focal point | Database / API | Frontend client | The owned-media row is the durable per-asset owner; the frontend only edits and consumes it. [VERIFIED: `backend/models/rom/_owned_media.py`] |
| Focal mutation authorization and concurrency | API / Backend | Database | `Scope.ROMS_WRITE` and `expected_version` already guard owner-scoped media mutations. [VERIFIED: `backend/endpoints/roms/media.py`, `backend/handler/database/roms_media_placements.py`] |
| Hero stage geometry and media rendering | Browser / Client | CDN/static content endpoint | The browser knows viewport and intrinsic media dimensions; the backend only streams protected bytes. [VERIFIED: `frontend/src/v2/components/GameDetails/GameHeroBanner.vue`, `backend/endpoints/roms/media.py`] |
| Desktop two-column detail shell | Browser / Client | None | `GameDetails.vue`, `GameHeroHead.vue`, `CoverColumn.vue`, and `gameDetails.css` own the current grid and scroll boundary. [VERIFIED: those files] |
| Global page-background continuation | Browser / Client | None | `useGameDetailsBackground` controls the route-scoped BackgroundArt start and fallback suppression. [VERIFIED: `frontend/src/v2/components/GameDetails/useGameDetailsBackground.ts`] |

## Existing Contract and File Map

| Concern | Existing implementation | Required phase change |
|---|---|---|
| Durable row | `backend/models/rom/_owned_media.py:RomOwnedMedia` has role/state/origin/path fields only. | Add nullable `focus_x` and `focus_y` decimals/percentages with a model-level range invariant. Keep them meaningful only for `hero` rows in the mutation handler. [VERIFIED: model file] |
| Migration | `0157_add_owned_media_hero.py` is the Hero-role migration and its downgrade guards data loss. | Add a new migration after the actual current Alembic head, not by filename sort. It must add nullable columns only, and downgrade must drop only those columns. [VERIFIED: `backend/alembic/versions/0157_add_owned_media_hero.py`; exact current head must be confirmed during implementation] |
| Response contract | `RomOwnedMediaSchema` serializes a media row and generated `RomOwnedMediaSchema.ts` mirrors it. | Add nullable focus fields to the backend schema, regenerate `frontend/src/__generated__/`, then use the generated fields. Do not edit generated output by hand. [VERIFIED: `backend/endpoints/responses/rom_media.py`, `frontend/src/__generated__/models/RomOwnedMediaSchema.ts`, `CLAUDE.md`] |
| Mutation boundary | `PUT /api/roms/{id}/media/hero` selects a Hero; `RomMediaPlacementMixin` locks the ROM and updates its version. | Add a sibling protected `roms.write` Hero-focus mutation in this same media boundary, with `media_id`, nullable `focus_x`, nullable `focus_y`, and `expected_version`. Reuse the locked row lookup, return canonical `DetailedRomSchema`, and report 409 on stale/invalid ownership. [VERIFIED: `backend/endpoints/roms/media.py`, `backend/handler/database/roms_media_placements.py`] |
| Editor | `HeroSubtab.vue` has the only Hero catalog UI and already hides mutations behind `useCan("rom.edit")`; `MediaManagementCard.vue` owns the preview button. | Keep selection/deletion/upload intact; add a focused preview overlay/action that records a normalized click coordinate only when `canManage`, displays a marker, saves immediately, and offers reset. The click must not trigger the existing carousel preview. [VERIFIED: `HeroSubtab.vue`, `MediaManagementCard.vue`] |
| Render | `GameHeroBanner.vue` renders Image/WebM and handles availability and reduced motion. | Resolve focus to `"${x}% ${y}%"` with 50/30 defaults for both media elements. Capture intrinsic ratio from image metadata and video metadata, emit stage metadata to the parent, and keep failed media from reserving a stage. [VERIFIED: `GameHeroBanner.vue`] |
| Current head layout | `GameHeroHead.vue` owns the two-column head, but Hero mode is fixed 300px and overrides cover width to 180px. | Make it a stage plus content overlay with CSS custom properties derived from renderer metadata. Keep 270px as one central detail-cover token and share desktop grid measurements with the lower columns. [VERIFIED: `GameHeroHead.vue`, `frontend/src/v2/tokens/index.ts`] |
| Tabs/panel | `GameDetails.vue` currently renders tabs and panel in an independent full-width lower content wrapper. | Move the desktop tab row, separator, and panel into the right grid column; provide a left support column below the cover for metrics/play time/related games. Mobile remains a stacked layout. [VERIFIED: `GameDetails.vue`, `gameDetails.css`] |
| Header controls | `GameHeader.vue` contains title/logo, metadata, actions and `PrevNextNav`; rating controls are in `GameActions`. | Move `PrevNextNav` to a tab-row composite and move the existing metrics/status affordance into the left support column without changing its existing mutation behavior. [VERIFIED: `GameHeader.vue`, `PrevNextNav.vue`, `frontend/src/v2/components/GameActions/GameMetricsSections.vue`] |
| Background and nav | `useGameDetailsBackground` suppresses only the global fallback with a Hero, while `AppNav.vue` is transparent until page scroll. | Make the stage, lower background start and nav glass cooperate without adding a full-width opaque band. Keep selected page art below the Hero and reduce it there, instead of retaining a second dominant artwork in the stage. [VERIFIED: `useGameDetailsBackground.ts`, `AppNav.vue`] |

## Standard Stack

No new package is needed. Use the existing Vue 3, TypeScript, FastAPI, SQLAlchemy, Alembic, generated OpenAPI contract, `@v2/lib`, Vue Router, and existing permission/mutation facilities. [VERIFIED: `CLAUDE.md`, `.claude/skills/{frontend-v2-components,frontend-v2-theming,frontend-v2-input,frontend-v2-patterns,backend-development}/SKILL.md`]

### Required implementation patterns

- Use semantic v2 tokens from `frontend/src/v2/tokens/index.ts`; change `layout.detailCoverWidth` from its current `240px` to the approved desktop token near `270px`, then consume `var(--r-cover-w)`. Do not hand-edit generated `styles/tokens.css`. [VERIFIED: `frontend/src/v2/tokens/index.ts`, `.claude/skills/frontend-v2-theming/SKILL.md`]
- Add new visual constants as semantic layout/color tokens with dark and light behavior. Do not introduce hex or `rgba()` literals outside token source, and use `color-mix` where token composition is enough. [VERIFIED: `.claude/skills/frontend-v2-theming/SKILL.md`]
- Use `html[data-bp~="..."]` and `useBreakpoint` for layout decisions, not new layout media queries. The only permitted media query in this surface is reduced-motion. [VERIFIED: `.claude/skills/frontend-v2-input/SKILL.md`]
- Preserve existing primitive use and native-button accessibility. A new focus click surface must be keyboard reachable or have a normal labelled action alternative; it must not make carousel preview inaccessible. [VERIFIED: `.claude/skills/frontend-v2-components/SKILL.md`, `MediaManagementCard.vue`]
- Keep endpoint logic thin. Put row validation and timestamp update in the existing handler mixin, route authorization in `backend/endpoints/roms/media.py`, and response shapes in `backend/endpoints/responses/`. [VERIFIED: `.claude/skills/backend-development/SKILL.md`]

## Focus Persistence Design

### Recommended API contract

Create a dedicated request schema, for example `OwnedHeroFocusRequest`, in `backend/endpoints/responses/rom_media.py` or the existing detail-request module closest to `OwnedHeroSelectionRequest`:

```python
class OwnedHeroFocusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    media_id: int = Field(gt=0)
    focus_x: float | None = Field(default=None, ge=0, le=100)
    focus_y: float | None = Field(default=None, ge=0, le=100)
    expected_version: UTCDatetime
```

The handler must reject a half-null request. The public contract is either a complete stored point or both values `null`; reset sends both `null`. This prevents an accidental renderer mix of a saved X and default Y. [ASSUMED: the existing schema style supports this exact shape; verify the preferred Pydantic model validator style in nearby code before implementation]

Use a `PUT /{id}/media/hero/focus` route, because `PUT /{id}/media/hero` already owns Hero selection and both operations are versioned catalog mutations. The handler should call `_get_locked_owned_media_rom`, find exactly the requested active owned Hero, set both fields, update `rom.updated_at`, flush, and let the endpoint serialize `_detailed_rom_response`. [VERIFIED: `backend/endpoints/roms/media.py`, `backend/handler/database/roms_media_placements.py`]

### Migration and rollback

The migration is additive: two nullable numeric columns on `rom_owned_media`; no data backfill and no file/library mutation. Existing and future non-Hero rows can remain null. The model should use a fixed decimal/precision appropriate for percentages rather than a floating-point comparison contract, while the API accepts bounded numeric percentage input. [ASSUMED: `Numeric(5,2)` is the preferred local SQLAlchemy representation; confirm existing project decimal conventions before choosing the exact type]

Downgrade only drops the two newly added nullable columns. It does not rewrite roles, pointers, paths, placements, or bytes, so it is reversible while deliberately discarding optional focal metadata. The migration must use the repository's cross-dialect Alembic/batch conventions and be placed after the actual head(s), which must be checked before it is created because this repository has historical merge branches. [VERIFIED: `.claude/skills/backend-development/SKILL.md`, `backend/alembic/versions/0157_add_owned_media_hero.py`]

### Rendering algorithm

`GameHeroBanner` can load an image's `naturalWidth/naturalHeight` and a video's `videoWidth/videoHeight`, then emit the ratio only after the same availability event that currently makes the Hero visible. The parent can set `--hero-stage-h` from `min(max(viewport-adjusted ratio result, token minimum), 45dvh)` and `--hero-stage-w` from the ratio and resulting height. At the cap, do not grow stage width with viewport width. The central sharp media uses `object-fit: contain` inside that measured stage and `object-position` from the persisted point. A second decorative copy behind it fills side space, is blurred, low-opacity, non-interactive and fades below the stage. [ASSUMED: runtime intrinsic-media event timing needs a focused implementation check; CSS cannot itself divide by an arbitrary loaded asset ratio]

The stage must reserve no extra fixed viewport shell height. Its maximum must additionally honor available first-screen space after navigation, title/action overlay, tab row, and a small visible panel start. This is the direct remedy for the current `.r-v2-det--with-hero { height: calc(100vh - ...) }` behavior, which traps the detail into a full-height flex layout. [VERIFIED: `frontend/src/v2/views/gameDetails.css`; sizing formula details are discretionary]

## Layout and Component Boundaries

Use focused composites instead of expanding existing near-limit files:

| Boundary | Recommendation | Reason |
|---|---|---|
| `GameHeroBanner.vue` | Keep media discovery, load/error state, intrinsic measurement and focal `object-position` here. | It is 112 lines and already the render-owner. [VERIFIED: file inspection] |
| New Hero-stage helper/composable | Put stage geometry calculations and CSS-variable values in a typed composable or small feature-local helper. | `GameDetails.vue` is 418 lines and `GameHeader.vue` 304 lines; this prevents size-limit pressure and makes the geometry one source of truth. [VERIFIED: file sizes] |
| `GameHeroHead.vue` | Own the layered stage, cover projection, and desktop overlay grid only. | It already owns the head grid and cover slot. [VERIFIED: file] |
| New `GameDetailTabRow.vue` | Compose desktop tabs and `PrevNextNav`, with compact icon-only next/previous behavior at tight desktop widths. | It moves a coherent row out of `GameHeader.vue` and avoids placing navigation over artwork. [VERIFIED: `GameHeader.vue`, `PrevNextNav.vue`] |
| New left-support composite | Compose existing per-user metrics/status, play time, and related games below `CoverColumn`; do not duplicate their data mutations. | D-07 and D-08 change layout ownership but not metric API behavior. [VERIFIED: `GameActions/GameMetricsSections.vue`, `GameDetails.vue`] |
| `gameDetails.css` | Own only page grid, first-screen reservation, column alignment, lower fade, and responsive stacking. | The seam currently comes from independently sized head/lower wrappers and Hero-only negative margins. [VERIFIED: `gameDetails.css`] |

Desktop should be one shared outer grid, `var(--r-cover-w) minmax(0, 1fr)`, bounded by `--r-page-max-w` and `--r-row-pad`. The Hero visual can be viewport-centered inside a full-bleed stage, but all functional content, tab separator, tab row and panel must align to that grid. This removes the current mismatch where the head owns one grid and the lower content returns to a full-width flex column, which is the likely source of the vertical seam. [VERIFIED: `GameHeroHead.vue`, `GameDetails.vue`, `gameDetails.css`]

On `sm-and-down`, retain the natural stacked order: stage, cover, title/actions, support information, tab row, panel. Use mount-gating only if a desktop-only duplicate would otherwise remain focusable. [VERIFIED: `.claude/skills/frontend-v2-input/SKILL.md`]

## Explicit Visual-Layer Removal Map

| Current layer | Why it reads as a frame/stripe | Required resolution |
|---|---|---|
| `GameHeroBanner` horizontal and vertical masks | Their transparent edges plus `cover` crop discard image composition and reveal competing page background. | Remove the multi-stop alpha mask; central image must remain fully readable in its computed stage. Use the blurred copy for soft overflow. [VERIFIED: `GameHeroBanner.vue`] |
| `GameHeroHead` fixed 300px Hero and 180px cover override | A 3.1:1 image at wide widths is cropped vertically and the cover loses hierarchy. | Drive stage from intrinsic ratio and cap; retain central 270px cover token in both modes. [VERIFIED: `GameHeroHead.vue`, `tokens/index.ts`] |
| Hero lower gradients/negative margins in `gameDetails.css` | Overlapping transparent-to-background layers make a horizontal dark lower band and can force content below the first viewport. | Remove Hero-only negative viewport sizing and replace it with one soft lower fade from the stage/background owner. [VERIFIED: `gameDetails.css`] |
| `GameHeader::before` and Hero-mode background | The oversized blurred pseudo-element and Hero radial treatment are separate contrast fields. | Use exactly one local, unbounded radial contrast field behind title/logo/platform/actions. Keep it local to content. [VERIFIED: `GameHeader.vue`] |
| Global BackgroundArt while Hero is visible | Background rotation continues and the Hero only suppresses the glass fallback, so two art systems remain visually active. | Keep global background below stage only, blurred/subdued near 15%; do not let it dominate inside the stage. [VERIFIED: `useGameDetailsBackground.ts`] |
| Transparent top navigation | Bright Hero art can reduce nav/account contrast; its scrolled-only glass has a hard state transition. | Apply a subtle, always-present Hero-route glass to navigation controls without creating a full-width dark content band. Keep normal navigation behavior elsewhere. [VERIFIED: `AppNav.vue`; exact integration point is discretionary] |

## Common Pitfalls and Required Guards

- **Stale focal save:** the Hero selection mutation changes `rom.updated_at`, so focus writes must carry the refreshed `expected_version` and use `useOwnedMediaMutation`-style canonical refresh on 409. [VERIFIED: `useHeroMedia.ts`, `useOwnedMediaMutation.ts`, `roms_media_placements.py`]
- **Unauthorized click surface:** `HeroSubtab` currently conditionally renders management actions using `canManage`; focal click/Reset must obey exactly the same condition and backend scope remains authoritative. [VERIFIED: `HeroSubtab.vue`, `media.py`]
- **Video parity:** focus needs to be applied to both `<img>` and `<video>`, and video dimensions arrive through `loadedmetadata`/`loadeddata`, not an image event. Preserve muted looping, `playsinline`, and reduced-motion behavior. [VERIFIED: `GameHeroBanner.vue`; video event choice is [ASSUMED] and must be implemented with browser-native event semantics]
- **Pointer coordinate error:** calculate `x/y` from the displayed preview element's content rect, clamp to `[0,100]`, and account for `object-fit` letterboxing. A click on letterboxed padding must map to the actual media bounds, not the card. [ASSUMED: exact preview-fit implementation must be selected during coding]
- **Generated contract drift:** backend schema changes require `npm run generate`, then the frontend must consume the generated fields rather than a local augmentation. [VERIFIED: `CLAUDE.md`]
- **Hard-coded responsive CSS:** use `data-bp` rules and existing global gutters. Do not add raw layout media queries for the four UAT widths. [VERIFIED: `.claude/skills/frontend-v2-input/SKILL.md`]
- **Duplicate focusable controls:** do not render both header and tab-row previous/next variants at one breakpoint. The desktop and compact row must preserve native button order for keyboard/gamepad. [VERIFIED: `.claude/skills/frontend-v2-input/SKILL.md`, `PrevNextNav.vue`]
- **Large-file regression:** `GameDetails.vue` is 418 lines and close to the 450-line phase threshold. Extract composites/composables before adding layout behavior there. [VERIFIED: file inspection, D-12]

## Documentation Updates Required

- Update `docs/BACKEND_ARCHITECTURE.md` to document focal fields as optional, per-owned-Hero metadata; the protected versioned focus route; validation and reset semantics; and that no automatic detection is implemented. Also update the `RomMediaPlacementMixin` description because it will own another Hero-specific mutation. [VERIFIED: current owned-media architecture section in `docs/BACKEND_ARCHITECTURE.md`]
- Update `docs/FRONTEND_ARCHITECTURE.md` ROM detail and Hero paragraphs. Replace the existing mask/300px/full-width descriptions with intrinsic ratio stage behavior, single contrast field, persisted focus defaults, desktop two-column tab/panel ownership, compact next/previous row, and mobile stack. [VERIFIED: `docs/FRONTEND_ARCHITECTURE.md:284-370,669-705`]
- Add concise domain comments only at non-obvious boundaries: persisted focus means a single complete nullable point; stage measurement only becomes active after renderable intrinsic dimensions; and shared desktop grid preserves cover/tab/panel alignment. Do not add phase identifiers or historical commentary. [VERIFIED: `CLAUDE.md`]
- New user-visible labels for focus marker/reset require the established locale workflow and parity, but translations should be kept minimal and only added where the control cannot be clearly labelled by existing text. [VERIFIED: `CLAUDE.md`; exact locale workflow not re-researched]

## Plan Boundaries and Wave Dependencies

Five executable plans are sufficient and remain below the eight-plan limit.

| Plan | Wave | Depends on | Scope and completion boundary |
|---|---:|---|---|
| 66-01 Durable Hero focus contract | 1 | None | ORM fields, additive migration with downgrade, response/request schema, protected endpoint/handler, generated TypeScript contract. No tests. |
| 66-02 Hero focus editor | 2 | 66-01 | `HeroSubtab`, reusable preview interaction as needed, immediate versioned save/reset/marker, permission and canonical-refresh behavior, minimal locale additions. |
| 66-03 Hero-stage renderer and tokenized geometry | 2 | 66-01 | Detail-cover token, intrinsic media measurement, focus position for Image/WebM, capped/centered sharp stage plus blurred continuation, removal of banner masks. |
| 66-04 Detail two-column reflow and visual-layer consolidation | 3 | 66-02, 66-03 | Shared desktop grid, cover projection and support column, tabs/panel right column, prev/next tab row, metrics relocation, background/nav/lower-fade/seam repair, mobile stack. |
| 66-05 Documentation and pre-UAT static evidence | 4 | 66-04 | Required architecture docs and concise code comments, targeted typecheck/lint/build only, truthful verification and UAT guide. No new tests, stories, browser harnesses, browser inspection, Docker, or external provider request. |

`66-02` and `66-03` may run in parallel after the contract. `66-04` depends on both because it consumes focus-aware stage rendering and moves the Hero-adjacent controls. The final plan is deliberately last so documentation describes the actual composition. [VERIFIED: component ownership above; dependency ordering is the research recommendation]

## Validation Architecture

The project has existing frontend and backend test infrastructure, but D-14 explicitly defers new tests, Storybook stories and every test suite until post-UAT approval. Therefore this phase has no Wave-0 test work and no test command in its plans. [VERIFIED: D-14, `CLAUDE.md`]

Pre-UAT technical evidence is limited to targeted frontend typecheck, lint, and production build, as permitted by the job. The human UAT validates the four desktop widths, two first-screen viewport heights, Hero switching, persistent focus/reset, no-Hero Kirby state and 390px mobile state in the actual dev environment. [VERIFIED: D-14 and phase context]

## Assumptions Log

| # | Claim | Risk if wrong | Resolution in plan |
|---|---|---|---|
| A1 | A two-decimal SQL percentage representation is the best local type for focus fields. | Migration model style could conflict with repository conventions. | Inspect existing bounded decimal columns before creating migration. |
| A2 | A dedicated `PUT /media/hero/focus` route is preferable to overloading selection. | Route naming could diverge from nearby endpoint conventions. | Keep route in the existing Hero media boundary and apply existing request/response naming. |
| A3 | CSS cannot derive a stage size from arbitrary loaded media dimensions, so runtime intrinsic measurement is needed. | A simpler existing helper may already exist. | Search reusable media dimension helpers before adding one. |
| A4 | Preview click mapping needs letterbox-aware coordinates. | Marker can be visibly incorrect for unusual image ratios if omitted. | Calculate within rendered media bounds and clamp before save. |

## Sources

### Primary
- `AGENTS.md`, `CLAUDE.md`, and `.claude/skills/{backend-development,frontend-v2-components,frontend-v2-theming,frontend-v2-input,frontend-v2-patterns}/SKILL.md`
- `.planning/phases/66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen/66-CONTEXT.md`
- `backend/models/rom/_owned_media.py`, `backend/models/rom/_aggregate.py`, `backend/endpoints/roms/media.py`, `backend/endpoints/responses/{rom_media.py,rom_detail.py}`, `backend/handler/database/roms_media_placements.py`, `backend/alembic/versions/0157_add_owned_media_hero.py`
- `frontend/src/v2/components/GameDetails/{GameHeroBanner.vue,GameHeroHead.vue,GameHeader.vue,HeroSubtab.vue,useHeroMedia.ts,useGameDetailsBackground.ts,CoverColumn.vue,MediaManagementCard.vue,MediaTab.vue,PrevNextNav.vue}`, `frontend/src/v2/views/{GameDetails.vue,gameDetails.css}`, `frontend/src/v2/tokens/index.ts`, `frontend/src/v2/components/AppShell/AppNav.vue`
- `docs/{BACKEND_ARCHITECTURE.md,FRONTEND_ARCHITECTURE.md}`

## Metadata

**Confidence breakdown:**
- Existing persistence/API architecture: HIGH, directly inspected.
- Existing v2 composition and visual-layer causes: HIGH, directly inspected.
- Exact final geometry constants and preview pointer mechanics: MEDIUM, locked target exists but browser UAT remains the authority.
- New package recommendations: not applicable, no package is needed.

**Research date:** 2026-12-09
**Valid until:** implementation begins or another phase changes the Hero/owned-media contract.
