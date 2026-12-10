---
phase: 67
slug: za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
status: approved
shadcn_initialized: false
preset: none
created: 2026-12-10
visual_check: false
---

# Phase 67 - UI Design Contract

> Visual and interaction contract for the v2 Game Details responsive head, tab
> rail, neighbour navigation, and shared wide-screen navigation frame. The
> approved reference is `za-20261209-kopf-entwurf-2.html`; its geometry wins
> when existing presentation differs.

## Design System

| Property | Value |
|---|---|
| Tool | none, existing RomM v2 design system |
| Preset | not applicable |
| Component library | Vue 3, Vuetify wrappers and v2 `ZA*` primitives |
| Icon library | Material Design Icons through existing `ZABtn` props |
| Font | existing `--r-font-sans` system stack |

This is a Vue/Vuetify token system, not a React shadcn project. No registry,
new primitive, raw Vuetify replacement, or third-party block is in scope.
Use `ZATabNav`, `ZABtn`, `GameHeroHead`, `CoverColumn`, `GameHeader`,
`PrevNextNav`, and `AppNav`; preserve their keyboard, pointer, touch, and
gamepad activation contracts.

## Responsive Layout Contract

The visual anchor is the Hero with its overlapping game-logo frame. Without a
Hero, the centered cover and title/logo take that role. Metadata, actions, tab
rail, and neighbours remain subordinate to this first-screen hierarchy.

### Shared frame and central scale

- Introduce one semantic, central Game Details scale token with value `1` by
  default. It becomes `1.2` only at viewport width at least `2400px` and
  height at least `1300px`, and `1.7` only at width at least `3400px` and
  height at least `1300px`.
- The ordinary content and navigation frame is centered and capped at `1920px`.
  At the two active large steps its cap is `2000px * scale`, constrained by
  viewport width, which is `2400px` and `3400px` respectively for the
  reference viewports.
- `AppNav` owns the shared centered frame for every v2 route. Its brand, primary
  navigation and user controls must be within that frame, while its glass strip
  can remain viewport-wide. Other routes inherit only this safe frame behavior,
  not Game Details typography or control enlargement.
- Game Details consumes the single central scale token for all phase-owned
  dimensions: font sizes, controls, cover, logo frames, spaces, tab rail,
  Hero-content frame, description width, and gallery geometry. Do not create
  independently scaled per-component values and do not use JavaScript geometry
  measurement for logos.
- On active large steps the Hero foreground is exactly the centered content
  frame width, its height remains `45dvh` (`648px` at `1440px` high), and its
  existing focus-point crop remains authoritative. Only the exterior continues
  the Hero as the existing blurred background. Body copy is capped at
  `900px * scale`; screenshot/gallery presentation uses four columns when the
  available panel width permits it.

### Breakpoint matrix

| Viewport band | Game Details head | Tabs and neighbours |
|---|---|---|
| `>= 1600px` | Desktop two columns. Default cover `270px`; Hero-logo frame `270 x 110px`; header logo without Hero `440 x 110px`. | Tabs are one non-wrapping horizontal scroll rail with right fade. Text neighbour buttons remain on its right. |
| `1200px-1599px` | Desktop two columns, existing token gutter and ordinary frame. | Tabs remain scrollable; icon-only previous/next controls stay on the row right. Accessible labels and tooltips remain present. |
| `900px-1199px` | Two columns without horizontal page overflow. Cover is `220px`, Hero-logo frame is `220 x 90px`, and the existing smaller responsive `--r-row-pad` is used. | Same scroll rail and icon-only neighbour controls as medium desktop. |
| `< 900px` | Logical stacked order: viewport-width Hero, Hero logo when available, cover, platform/actions, tabs, neighbours. Cover is `240px` at portrait-tablet widths and `195px` below `600px`. | Tabs remain a horizontally scrollable, non-wrapping rail with a right fade. Neighbours become a separate row below tabs with two equal-width text buttons. |

- Continue using `html[data-bp]` and the shared responsive attributes, not
  component-local layout media queries. The implementation needs an explicit
  `900px` presentation boundary in the existing breakpoint architecture because
  the approved contract deliberately differs from the generic `sm/md` split.
- Use `var(--r-row-pad)` for horizontal gutters. Never add a competing local
  phone gutter. All page roots must have `min-width: 0` and no child may force
  document horizontal overflow.
- A stacked Hero is full viewport width. With Hero and logo, the `max 320 x
  90px` fixed logo frame is centered and overlaps the lower Hero fade in normal
  flow, removing the empty dark strip. Without Hero, the same logo frame is at
  the title position below the cover. With no logo, render the existing text
  title instead.
- Every logo image uses `max-inline-size: 100%`, `max-block-size: 100%`,
  intrinsic aspect ratio, centered alignment, and the required bottom alignment
  in Hero-logo frames. It must never escape its CSS frame, cover, navigation,
  or viewport. The cover begins `14px` below a Hero-logo frame. With no Hero
  logo, it begins `24px` below the navigation. The Hero-logo frame begins
  `16px` below the navigation.

### Tab and neighbour interaction

- `ZATabNav` owns reachable, semantic tab behavior. Its visible rail has
  `overflow-x: auto`, no wrapping, and a non-interactive right-edge fade. The
  fade must not hide an unavailable clipped tab or block horizontal touch,
  wheel, keyboard, gamepad, or pointer access to it.
- `PrevNextNav` retains route-safe ordering and native button activation. At
  `>=1600px`, display its localized text buttons in the tab row. From `900px`
  through `1599px`, render icon-only controls in the row with localized
  `aria-label` and existing destination tooltip. Below `900px`, render
  localized `"‹ Previous game"` and `"Next game ›"` equivalents as two equal
  full-row buttons. Disabled edge buttons preserve their disabled state.
- Mount-gate, rather than visually hide, controls whose variant is not active,
  so hidden focusable controls never enter keyboard or gamepad navigation.
  Preserve natural DOM order: tabs first, then neighbours in the stacked row.
- Existing button focus treatment remains modality-gated. Touch targets on the
  stacked row remain at least `--r-touch-target` (`44px`).

## Spacing Scale

Use the existing 4px v2 scale and add only semantic aliases in
`tokens/index.ts` when a new phase value cannot be expressed as a scaled
existing token.

| Token | Value | Usage |
|---|---:|---|
| `--r-space-1` | 4px | compact icon/internal gaps |
| `--r-space-2` | 8px | compact tab/control spacing |
| `--r-space-3` | 12px | rail and paired-control gaps |
| `--r-space-4` | 16px | normal element spacing, Hero-logo-to-nav inset |
| `--r-space-5` | 20px | compact section separation |
| `--r-space-6` | 24px | no-logo cover-to-navigation clearance |
| `--r-space-8` | 32px | major stacked separation |
| `--r-space-12` | 48px | desktop column gap baseline |

Exceptions: semantic `14px` Hero-logo-to-cover clearance is already an
approved geometry token, not a general spacing-scale addition. All values
participating in large viewports multiply through the single scale token.

## Typography

Existing v2 typography tokens remain the only source. Scale the resulting
computed values centrally on Game Details at active large steps.

| Role | Size | Weight | Line Height |
|---|---:|---:|---:|
| Metadata label | 13px | 400 | 1.4 |
| Body and tab label | 14.5px | 400 | 1.4 |
| Navigation and action label | 17px | 600 | 1.4 |
| Game title/display | 32px | 600 | 1.1 |

At the `1.2` and `1.7` Game Details steps, body copy therefore resolves to
approximately `17px` and `24px`. Do not add a separate large-display type
scale to other routes.

## Color

| Role | Value | Usage |
|---|---|---|
| Dominant (60%) | `--r-color-bg` | page, Hero continuation and base surface |
| Secondary (30%) | `--r-color-panel`, `--r-color-border` | navigation glass, tab separator and outlined controls |
| Accent (10%) | `--r-color-brand-primary` | selected tab indicator, selected navigation destination and focused interactive state |
| Destructive | existing semantic danger token | not used by this phase |

Accent is reserved for the selected tab/navigation state and modality-gated
focus state. It is not a decoration for every tab, button, or Hero asset. No
hex or `rgba()` literal may be introduced outside the token source.

## Copywriting Contract

No new strings are required for the visual reflow. Reuse existing localized
ROM and navigation copy across all locales.

| Element | Copy |
|---|---|
| Primary CTA | existing game action, for example localized `Play` |
| Neighbour actions | existing localized `Previous game` and `Next game` labels, including directional icon in visual variants |
| Empty state heading | existing detail-tab empty state, unchanged |
| Empty state body | existing detail-tab recovery/action copy, unchanged |
| Error state | existing `PrevNextNav` failure behavior logs and hides unavailable navigation, no new visible copy in scope |
| Destructive confirmation | none |

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|---|---|---|
| none | none | not applicable |

## Validation and Handoff Contract

- Before human UAT, run only frontend typecheck, scoped lint/format check, and
  production build. `visual_check` is false. Do not add or run tests, Stories,
  browser automation, screenshots, browser/UAT harnesses, or external-provider
  requests.
- The implementation report must contain the required DOM
  `getBoundingClientRect` Soll/Ist table for all seven requested viewport sizes,
  Hero/no-Hero variants, and representative tall/wide real logos. Record Hero
  width and height, cover width, logo-frame width and height, logo-to-navigation
  and logo-to-cover distances, no-logo cover top, content frame width, body
  font size, tab-row location, and neighbour-control variant/location.
  Deviations over `4px` require an explicit reason in the report.
- UAT directions must separate the phase changes from any visually unchanged
  shared navigation-frame behavior. Human Dev-browser UAT, not agent browser
  inspection, checks all stated routes, viewports, scrolling tabs, controls,
  no-overflow behavior, and logo containment.
- Update `docs/FRONTEND_ARCHITECTURE.md` with the ownership boundary: `AppNav`
  owns the shared centered navigation frame, while Game Details owns its local
  scale tier, responsive head geometry, and tab/neighbour placement.

## Checker Sign-Off

- [ ] Dimension 1 Copywriting: PASS
- [ ] Dimension 2 Visuals: PASS
- [ ] Dimension 3 Color: PASS
- [ ] Dimension 4 Typography: PASS
- [ ] Dimension 5 Spacing: PASS
- [ ] Dimension 6 Registry Safety: PASS

**Approval:** pending
