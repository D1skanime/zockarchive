# Phase 67: Game Details responsive head, tabs, and wide navigation - Research

**Researched:** 2026-12-10
**Domain:** Vue 3 v2 responsive layout, CSS tokens, game-detail composition, and application navigation
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

### Responsive Game Details geometry
- **D-01:** At 900px and above, retain the two-column detail layout. From 900px to 1200px use a 220px cover and 220px by 90px Hero-logo frame with the existing responsive gutter token, without horizontal overflow.
- **D-02:** Below 900px, stack Hero, logo or title, cover, platform/actions, tabs, then a separate full-width neighbour row. The Hero spans the viewport; Hero logos overlap its lower fade in normal flow. No-Hero logos remain at the title position below the cover.
- **D-03:** Mobile cover width is 195px, portrait-tablet cover width is 240px, and stacked logo frames are centered and constrained to 320px by 90px.

### Tabs and neighbours
- **D-04:** Tabs never wrap or clip. Their rail scrolls horizontally with a right fade, preserving every reachable tab.
- **D-05:** At 1600px and wider, neighbours are text buttons on the tab row. From 900px through 1599px they are icon buttons on that row. Below 900px they are a separate row of two equally wide text buttons.

### Wide-screen frame and scale tiers
- **D-06:** All global navigation content is aligned to the same centered content frame as page content on every v2 route. At ordinary sizes the frame is at most 1920px.
- **D-07:** Only where viewport height is at least 1300px, a single central scale token applies at 2400px width (1.2) and 3400px width (1.7). The Game Details page scales typography, controls, cover, logo frames, gaps, tabs, Hero content frame, text width, and gallery columns together. Other routes inherit only the safe global navigation frame scaling.
- **D-08:** Large Hero stages are frame-wide, retain their 45% viewport-height cap and focus point, and use blurred Hero continuation outside the frame. The design does not use JS layout measurement for logo geometry.

### Validation and documentation
- **D-09:** Before UAT only typecheck, lint, and build are run. Browser checks, screenshots, browser harnesses, and new tests are explicitly deferred to the human Dev-browser UAT and post-acceptance work.
- **D-10:** The phase must record a DOM-measurement Soll/Ist table for every requested viewport and Hero/logo variant, with deviations above four pixels explicitly justified. Architecture documentation describes shared frame and responsive-head ownership.

### the agent's Discretion
Choose the smallest set of existing v2 components and semantic tokens that realizes the locked geometry. New tokens must be centralized; avoid a broad refactor outside the affected detail head, navigation shell, and documentation.

### Deferred Ideas (OUT OF SCOPE)

Tests, Stories, browser automation, screenshots, and live-provider requests are deferred until the human has accepted the visual UAT.
</user_constraints>

## Project Constraints (from AGENTS.md and CLAUDE.md)

- Change only the active Vue v2 surface under `frontend/src/v2`; v1 is frozen. [VERIFIED: repository instructions]
- Use existing `ZA*` primitives, `html[data-bp]` responsive attributes, semantic tokens, and `--r-row-pad`; do not introduce raw layout media queries, raw Vuetify controls, CSS color literals, or JavaScript logo measurement. [VERIFIED: `.claude/skills/frontend-v2-{components,input,theming}/SKILL.md`]
- Preserve native DOM order, keyboard, touch, and gamepad activation. Icon-only controls require localized accessible labels and existing tooltips. Hidden focusable variants must be mount-gated. [VERIFIED: `.claude/skills/frontend-v2-input/SKILL.md`; `67-UI-SPEC.md`]
- Do not add or run tests, Stories, browser automation, screenshots, or external-provider requests before live UAT. The allowed pre-UAT checks are typecheck, scoped lint/format, and build. [VERIFIED: `67-CONTEXT.md`; `67-UI-SPEC.md`]
- Keep production Vue, TypeScript, and CSS files decomposed. New runtime files target at most 500 logical lines. Update architecture documentation together with changed ownership. [VERIFIED: `CLAUDE.md`]

## Summary

The existing v2 detail page already has the required ownership split: `GameHeroHead` owns the hero/header composition, `CoverColumn` owns a CSS-bounded logo frame plus cover, `GameDetailTabRow` owns the tab/neighbour placement, `PrevNextNav` owns the route-safe neighbour algorithm, and `AppNav` owns the global top navigation. [VERIFIED: source inspection of the listed files]

The implementation should extend these owners rather than introduce a new primitive or a duplicate layout tree. `ZATabNav` already exposes a horizontally scrollable, non-wrapping tablist and correctly accounts for `scrollLeft` when positioning its indicator. The detail row needs an outer rail wrapper/fade and responsive mount-gating of explicit `PrevNextNav` presentation variants. [VERIFIED: `frontend/src/v2/lib/primitives/ZATabNav/ZATabNav.vue`; `GameDetailTabRow.vue`]

The main architectural gap is a phase-specific 900px presentation boundary. Current `useBreakpoint` only emits Material-style bands at 600, 960, 1280, and 1920px, while the approved contract switches at 900px and has 1600px and wide-height scale conditions. Extend the shared breakpoint attribute vocabulary centrally, then consume its attributes in CSS. This retains the established no-component-media-query contract. [VERIFIED: `useBreakpoint/index.ts`; `67-UI-SPEC.md`]

**Primary recommendation:** Extend the existing responsive attribute/token system once, then make `GameHeroHead`, `CoverColumn`, `GameDetailTabRow`, `PrevNextNav`, `GameHeroBanner`, `gameDetails.css`, `AppNav`, and the architecture document consume the resulting semantic contract.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|---|---|---|---|
| Responsive detail composition and scale scope | Browser client, `GameDetails` and `gameDetails.css` | Token source | It composes the head, support rail, tabs, panel, text width, and gallery context. |
| Hero artwork crop, frame-width stage, blurred continuation | Browser client, `GameHeroHead` / `GameHeroBanner` | `useHeroStageGeometry` | These components already receive intrinsic media dimensions and preserve the owner-supplied focus point. |
| Fixed logo frame and cover relationship | Browser client, `CoverColumn` / `GameHeader` | Token source | Fixed CSS geometry contains arbitrary logo proportions without runtime measurement. |
| Tab reachability and right fade | Browser client, `GameDetailTabRow` | `ZATabNav` | The primitive owns semantic tabs and horizontal scrolling; the feature row owns adjacent controls and decorative fade. |
| Previous/next data ordering and routing | Browser client, `PrevNextNav` | Vue Router and gallery store | It already resolves direct versus gallery provenance and preserves query state. |
| Presentation-specific neighbour controls | Browser client, `GameDetailTabRow` / `PrevNextNav` | `ZABtn` | The feature owns whether controls share a row or stack; the composite retains button semantics and disabled state. |
| Centered global navigation frame | Browser client, `AppNav` | shared layout tokens | The header strip remains viewport-wide, while its internal content aligns with page content on every v2 route. |
| Static layout token generation | Build/static, `tokens/index.ts` | generated `styles/tokens.css` | Tokens are source-defined and regenerated by the established build step. |
| Architecture ownership description | Documentation, `docs/FRONTEND_ARCHITECTURE.md` | component comments | It explains discoverable shared-frame and detail-layout responsibility. |

## Standard Stack

| Existing facility | Purpose in this phase | Prescriptive use |
|---|---|---|
| Vue 3 SFCs | Feature composition and mount-gating | Retain the existing feature composites and use `v-if` for inactive neighbour variants. |
| `useBreakpoint` plus `html[data-bp]` | Responsive state | Add only centrally named breakpoint/height tokens needed by the locked 900, 1600, 2400, and 3400 rules. |
| `frontend/src/v2/tokens/index.ts` | Token source of truth | Add semantic scale/frame/detail aliases here, then regenerate `tokens.css`; never hand-edit generated CSS. |
| `ZATabNav` | Tab roles, arrow-key navigation, horizontal overflow | Reuse unchanged for semantics and scrolling. |
| `ZABtn` | Neighbour activation and accessible controls | Reuse for text, icon, disabled, tooltip, and focus contracts. |
| `GameHeroBanner` | Focused sharp Hero and blurred backdrop | Keep focus point and asset-error lifecycle intact while constraining the sharp stage to the content frame at active large tiers. |

No new external package is required. [VERIFIED: phase scope and existing codebase]

## Existing Component and Token Inventory

| Owner | Current useful contract | Required phase extension |
|---|---|---|
| `GameDetails.vue` | Composes Hero, cover slot, support column, tab row, panel, and background boundary. Tracks Hero/logo visibility. | Add only the page-level scale/frame class or custom-property scope needed for the central token. Keep data/API flow unchanged. |
| `gameDetails.css` | Defines two-column lower grid, Hero tab offset, support clearance, and `sm-and-down` stacked lower content. | Make the explicit 900px stacked boundary, central scale aliases, bounded body copy, no-overflow guards, and active-tier gallery rule live here. |
| `GameHeroHead.vue` | Uses two-column content grid and already makes Hero-logo content normal-flow on narrow layouts with a negative top margin. | Rework its selectors to the 900px contract, preserve normal-flow overlap, and apply the 220px tablet-landscape geometry through tokens. |
| `CoverColumn.vue` | Has fixed Hero logo frame, `max-inline/block-size:100%`, centered object containment, and a 14px logo-cover gap. | Use explicit 195px/240px stacked cover sizes and frame aliases. Keep the logo image bounded and bottom-aligned. |
| `GameHeader.vue` | Owns no-Hero title/logo, metadata, and actions. [VERIFIED: component interface used by `GameHeroHead.vue`] | Keep no-Hero logo in its title position. Its frame dimensions must consume central scale aliases rather than an independent large rule. |
| `GameDetailTabRow.vue` | Flexes `ZATabNav` beside one `PrevNextNav`; currently hides medium labels by `font-size:0`. | Split layout from behaviour: visible scroll rail plus overlay fade, and mount exactly one of desktop-text, desktop-icon, or stacked-text neighbour presentations. |
| `PrevNextNav.vue` | Owns data load, visible state, disabled edges, route query retention, localized labels and tooltips. | Accept a compact presentation prop or slots/classes so it changes only presentation, not navigation data logic. Avoid duplicate API watches or route logic. |
| `ZATabNav.vue` | `overflow-x:auto`, no wrapping, tab role, keyboard arrow/Home/End, indicator with scroll offset. | Do not reimplement tab scrolling. Keep it inside a `min-width:0` flex child; provide fade from the owning detail row. |
| `AppNav.vue` | Fixed full-width glass strip with inner grid, global gutter, and `sm-and-down` center-pill collapse. | Add a centered inner frame using the shared frame token, preserving viewport-wide strip and existing mobile behavior. |
| `useHeroStageGeometry.ts` | Uses actual media dimensions only to determine renderable Hero size, bounded by `45dvh`; emits CSS variables. | It may continue this media-stage calculation. It must not be used to derive logo/frame geometry. Active wide tiers need frame-width stage output while retaining `45dvh` cap. |
| `GameHeroBanner.vue` | Renders sharp `--r-hero-stage-w` layer and viewport-wide blurred backdrop at the focus point. | At active tiers, sharp layer width equals frame width and backdrop stays viewport-wide. |
| `ScreenshotsTab.vue` | Overview screenshots are three columns on desktop, two on small, one on xs. | Add the fourth-column outcome only through the Game Details large-scale scope and sufficient available panel width. |

## Approved Geometry Translation

| Condition | Required geometry | Token/CSS implementation guidance |
|---|---|---|
| Normal desktop, `>=1600px` | Cover 270px, Hero logo frame 270x110px, no-Hero header frame 440x110px, text neighbour buttons | Existing base values become scale-aware aliases. |
| Medium desktop, 1200-1599px | Existing two columns and ordinary frame, icon-only neighbours | Reserve a fixed control slot so the tab rail does not run under icons. |
| Tablet landscape, 900-1199px | Two columns, cover 220px, Hero logo 220x90px, responsive global gutter | Use new central detail aliases, not local literals. `minmax(0, 1fr)` on all right columns prevents overflow. |
| Stack, 600-899px | Full-width Hero, centered max 320x90 logo overlap, 240px cover, then platform/actions, tabs, separate equal neighbour row | Use the new 900 attribute rather than `sm-and-down`, because 900-959 must be two-column. |
| Stack, `<600px` | Same order, 195px cover | Reuse the existing `xs` attribute for only this cover-size refinement. |
| No Hero | Logo at title position, or text title if no usable logo, no Hero overlap | Preserve `GameHeader` ownership and `GameHeroHead` `logoSrc` handoff. |
| Hero logo | Frame begins 16px below nav, cover begins 14px below frame | Existing `detailHeroLogoNavGap` and `detailHeroLogoCoverGap` are canonical semantic tokens. |
| No Hero logo | Cover begins 24px below navigation | Express through existing `space.6` alias, scaled with the page token when active. |
| Large 2560x1440 | Scale 1.2, frame 2400px, cover 324px, logo 324x132px, 17px body | Only apply when both min-width 2400 and min-height 1300 attributes are active. |
| Large 3440x1440 | Scale 1.7, frame 3400px, cover 459px, logo 459x187px, body about 24px | Only apply when both min-width 3400 and min-height 1300 attributes are active. |

The binding reference independently states all values above, including a 45% viewport-height Hero and 900px body-copy base maximum. [VERIFIED: `/home/d1sk/ki-run/tasks/assets/za-20261209-kopf-entwurf-2.html`, rule text and rendering logic]

## Recommended Implementation Pattern

### 1. Central responsive vocabulary and tokens

Extend `useBreakpoint` with named query refs and `data-bp` tokens for the phase boundaries, preferably names expressing the capability rather than exact device types, for example `detail-stacked` for `max-width:899.98px`, `detail-two-column` for `min-width:900px`, `detail-neighbour-text` for `min-width:1600px`, `wide-1`/`wide-2` and `tall` for the large-tier conjunction. [VERIFIED: the composable is the sole source of HTML responsive attributes]

Place the central Game Details scale in the page root scope. Derived aliases should multiply existing semantic source tokens, for example `--r-det-scale`, `--r-det-frame-max-w`, `--r-det-cover-w`, `--r-det-logo-frame-w`, `--r-det-logo-frame-h`, and scale-aware gap/type aliases. `AppNav` consumes only the shared frame cap, not `--r-det-scale` typography/control aliases. [VERIFIED: `67-UI-SPEC.md`; existing token architecture]

### 2. Fixed logo frame, not measured logo

Keep `CoverColumn`'s explicit frame element. Its inner image must retain `inline-size:auto`, `block-size:auto`, `max-inline-size:100%`, `max-block-size:100%`, centered placement, `object-fit:contain`, and `align-items:flex-end` for Hero-logo frames. The no-Hero frame remains in `GameHeader`. Do not inspect rendered logo bounds to set dimensions. [VERIFIED: `CoverColumn.vue`; `67-UI-SPEC.md`]

### 3. Tab rail beside reserved controls

Structure the row as a `min-width:0` rail region and a sibling control region. The rail continues to use `ZATabNav`; place an `aria-hidden` non-interactive gradient or mask over its right edge inside the rail region, above the scrolling content with `pointer-events:none`. The reserved control region must be excluded from the scrolling rail width at desktop sizes. Below 900px, tabs occupy their own row and the two neighbour controls mount directly after it in DOM order. [VERIFIED: `ZATabNav.vue`; `67-UI-SPEC.md`]

### 4. Neighbour control variants

Keep one route/data implementation in `PrevNextNav`. It should render one presentation at a time using a typed presentation prop: `text`, `icon`, or `stacked`. For icon mode, retain localized `aria-label` and destination tooltip while visually omitting label text through component props/template, not a `font-size:0` CSS hiding technique. For stacked mode, both `ZABtn` instances receive equal flex basis, `min-height:var(--r-touch-target)`, text plus directional icon, and their existing disabled state. [VERIFIED: `PrevNextNav.vue`; `67-UI-SPEC.md`]

### 5. Wide Hero and global frame

Keep the `AppNav` header strip full width. Bound only its `.r-v2-nav` content with `width:min(100%, var(--r-page-frame-max-w))` and centered margin. Apply the same frame cap to the detail foreground. At active large tiers, `GameHeroBanner` sharp stage resolves to the frame width, while its backdrop remains a viewport-wide blurred continuation. Preserve `object-position` computed from owned-media focus data. [VERIFIED: `AppNav.vue`; `GameHeroBanner.vue`; `67-UI-SPEC.md`]

## Common Pitfalls

### Generic `sm-and-down` conflicts with the 900px decision

**What goes wrong:** The current 960px Material split stacks 900-959px despite the approved two-column tablet-landscape requirement.
**Avoidance:** Add a central 900px responsive attribute and migrate only the relevant Game Details selectors. Do not change global meaning of existing `sm-and-down`. [VERIFIED: `useBreakpoint/index.ts`; `GameHeroHead.vue`; `gameDetails.css`]

### Flex children cause document overflow

**What goes wrong:** A tab rail or right column can retain intrinsic width and push the page beyond the viewport.
**Avoidance:** Ensure every flex/grid path between root, lower content, right column, rail region, and tablist has `min-width:0`; give only the tablist `overflow-x:auto`. Never place long tabs or control labels in a page-level scrolling container. [VERIFIED: existing `min-width:0` usage in `GameHeroHead.vue`, `gameDetails.css`, and `ZATabNav.vue`]

### CSS-hidden controls remain focusable

**What goes wrong:** Rendering text, icon, and stacked versions together then hiding two with CSS leaves hidden buttons in tab and gamepad order.
**Avoidance:** Mount-gate each variant by breakpoint and let only the active variant exist. [VERIFIED: `frontend-v2-input/SKILL.md`; `67-UI-SPEC.md`]

### Existing `font-size:0` icon treatment is insufficient

**What goes wrong:** It retains an inaccessible or fragile text layout and does not establish the approved fixed icon-control slot.
**Avoidance:** Give `PrevNextNav` an explicit icon variant that keeps accessible names/tooltips but does not render visible button label text. [VERIFIED: `GameDetailTabRow.vue`; `PrevNextNav.vue`]

### Shared page max width does not automatically align navigation

**What goes wrong:** Detail content is limited by `--r-page-max-w`, but current `.r-v2-nav` is full width with only outer gutter, so navigation separates from content at 3440px.
**Avoidance:** Use one shared frame-cap variable for both the `AppNav` inner grid and page frames. [VERIFIED: `AppNav.vue`; `gameDetails.css`; `tokens/index.ts`]

### Scale leaks to other routes

**What goes wrong:** Scaling `--r-font-size-*`, `--r-nav-h`, or base global tokens on `<html>` enlarges unrelated routes.
**Avoidance:** Scope detail-only aliases beneath `.r-v2-det`; scope global navigation only to its frame width cap. Do not globally multiply typography or control dimensions. [VERIFIED: `67-CONTEXT.md`; `67-UI-SPEC.md`]

### Hero regression through a changed crop owner

**What goes wrong:** Replacing `object-position` or deriving artwork size from logo/cover dimensions loses the stored focus crop.
**Avoidance:** Preserve `GameHeroBanner` focus computation and `useHeroStageGeometry` media lifecycle. Change only CSS frame limits for active large tiers. [VERIFIED: `GameHeroBanner.vue`; `useHeroStageGeometry.ts`]

### Documentation becomes stale

**What goes wrong:** `FRONTEND_ARCHITECTURE.md` currently documents the older generic desktop/mobile detail arrangement and does not name the shared AppNav frame contract.
**Avoidance:** Update the ROM detail and layout sections in the same plan, naming AppNav as frame owner and Game Details as scale/head/tab owner. [VERIFIED: `docs/FRONTEND_ARCHITECTURE.md`; `CLAUDE.md`]

## Don’t Hand-Roll

| Problem | Do not build | Use instead | Why |
|---|---|---|---|
| Horizontal tab semantics and arrow navigation | A new custom tab scroller | `ZATabNav` | It already implements tab roles, focus, keyboard/gamepad-compatible arrows, overflow scrolling, and indicator offsets. |
| Button activation and disabled state | Native custom buttons | `ZABtn` via `PrevNextNav` | It preserves current tooltip, accessibility, input-modality, and theme contracts. |
| Direct-versus-gallery neighbour ordering | A second route/store resolver | `PrevNextNav` | It already protects provenance, stale async requests, and query persistence. |
| Hero blur/focus rendering | A parallel Hero layout | `GameHeroBanner` | It already owns owned-media focus, failure behavior, media choice, reduced motion, and non-interactive layers. |
| Responsive pixel detection in components | Window resize listeners or ad hoc media queries | Extended `useBreakpoint` attribute vocabulary | This remains centralized and works for teleported/global UI. |

## Validation Requirements

No automated tests, Storybook changes, browser automation, screenshots, or agent browser inspection belong in this phase before human UAT. [VERIFIED: `67-CONTEXT.md`; `67-UI-SPEC.md`]

The implementation plan must reserve final verification for:

1. `npm run typecheck`, scoped lint/format checking, and `npm run build`, including token regeneration when `tokens/index.ts` changes. [VERIFIED: `67-UI-SPEC.md`; `pre-pr-verification/SKILL.md`]
2. A reportable DOM Soll/Ist table, gathered only in the human Dev-browser UAT, for 1366x768, 1920x1080, 2560x1440, 3440x1440, 1024x768, 768x1024, and 390x844. [VERIFIED: `67-UI-SPEC.md`; binding reference]
3. Each requested Hero/no-Hero and real-logo variation, including Diablo IV tall logo 1777 and wide logo 1781. Record `getBoundingClientRect` values for Hero width/height, cover width, logo frame width/height, nav-to-logo and logo-to-cover distances, no-logo cover top, frame width, body font, tab row, and neighbour variant/location. Deviations over 4px require a written exception. [VERIFIED: job acceptance criteria; `67-UI-SPEC.md`]
4. Human checks that `scrollWidth === window.innerWidth`, all tabs are horizontally reachable, neighbour actions work, the logo never enters navigation/cover space, and the global nav aligns on Home, Platform, Collection, Search, Settings, and Game Details. [VERIFIED: job acceptance criteria]

## Documentation Work

Update `docs/FRONTEND_ARCHITECTURE.md` in its layout/ROM-detail sections with these stable ownership boundaries:

- `AppNav` owns the viewport-wide navigation strip and the centered shared content frame used across v2 routes.
- `GameDetails` owns its local large-tier scale scope, 900px responsive detail geometry, text-width and gallery refinements, and tab/neighbour placement.
- `GameHeroHead`/`GameHeroBanner` own Hero composition and focused sharp-plus-blurred artwork. `CoverColumn`/`GameHeader` own fixed logo-frame placement with bounded intrinsic artwork. `PrevNextNav` owns neighbour data/routing, while the row selects its mounted presentation.

This is required documentation, not a historical phase note. [VERIFIED: `CLAUDE.md`; existing architecture document]

## Open Questions

None. The visual contract, involved components, exact breakpoints, and pre-UAT validation boundary are all specified. [VERIFIED: `67-CONTEXT.md`; `67-UI-SPEC.md`; binding reference]

## Sources

### Primary

- [VERIFIED: `/home/d1sk/ki-run/tasks/assets/za-20261209-kopf-entwurf-2.html`] Binding rule text and reference rendering calculations.
- [VERIFIED: `.planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation/67-CONTEXT.md`] Locked phase decisions.
- [VERIFIED: `.planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation/67-UI-SPEC.md`] Approved component, interaction, scaling, and handoff contract.
- [VERIFIED: `frontend/src/v2/components/GameDetails/{GameHeroHead,CoverColumn,GameDetailTabRow,PrevNextNav,GameHeroBanner}.vue`] Current feature ownership and CSS behaviour.
- [VERIFIED: `frontend/src/v2/views/{GameDetails.vue,gameDetails.css}`] Detail composition and lower-grid ownership.
- [VERIFIED: `frontend/src/v2/components/AppShell/AppNav.vue`] Current global-navigation structure.
- [VERIFIED: `frontend/src/v2/composables/useBreakpoint/index.ts`; `frontend/src/v2/tokens/index.ts`; `frontend/src/v2/lib/primitives/ZATabNav/ZATabNav.vue`] Central responsive, token, and tab contracts.
- [VERIFIED: `docs/FRONTEND_ARCHITECTURE.md`; `CLAUDE.md`; `.claude/skills/frontend-v2-{components,input,theming}/SKILL.md`] Architecture and repository constraints.

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH, all required facilities already exist in the repository.
- Architecture: HIGH, current ownership boundaries and extension points were read directly.
- Risks and validation: HIGH, constraints are explicitly locked by the approved context and UI specification.

**Research date:** 2026-12-10
**Valid until:** Phase completion, because this is repository-local implementation research.
