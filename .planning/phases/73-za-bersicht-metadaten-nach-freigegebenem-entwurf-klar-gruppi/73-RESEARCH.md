# Phase 73: ZA: Übersicht-Metadaten nach freigegebenem Entwurf klar gruppieren - Research

**Researched:** 2026-12-13
**Domain:** v2 Game Details Overview metadata composition
**Confidence:** HIGH

## User Constraints (from CONTEXT.md)

### Locked Decisions

> Show existing fields only, grouped as Spielinformationen, Genre und Themen, Entwicklung und Spielwelt, and Altersfreigaben where each group has content.
>
> Keep platform-appropriate release information, player count, game modes, and other available base facts together under Spielinformationen.
>
> Keep genres and themes together as wrapping chips, with no overlap, truncation, or empty placeholders.
>
> Keep developers, publishers, other companies, franchises, and collections together without merging values or losing their distinct roles.
>
> Keep all age-rating data and existing logo/fallback accessibility intact.
>
> Render the primary ratings together as a dedicated group.
>
> Progressively disclose further regional ratings when present so a long list does not overwhelm the Overview; disclosure must stay keyboard accessible.
>
> Do not delete ratings or change their regional/category association.
>
> Use aligned label-value rows on wide layouts.
>
> Retain the same semantic order on tablet and mobile, with fields stacking or wrapping naturally rather than clipping or overlapping.
>
> Reuse existing v2 primitives, typography, layout utilities, and tokens. Do not add a broad primitive refactor unless a missing small base component is strictly necessary.
>
> Do not change the game head, Hero, cover, logo, background/transition, screenshots/artwork, media management, other tabs, navigation, buttons, or downloads. Do not rename tabs or introduce RA/files cleanup.
>
> Do not add tests, Storybook stories, browser automation, provider calls, test data, containers, or a separate UAT server before live UAT.
>
> Before UAT, run only TypeScript typecheck, relevant lint/format validation, and production build. Root performs the browser UAT on the job branch.

### the agent's Discretion

> Select the smallest composition boundary and exact responsive CSS mechanics that preserve the approved visual contract and existing API shapes.
>
> The referenced `tasks/assets/za-20261213-metadaten-entwurf.html` is absent from this checkout. The explicit approved description above is therefore the canonical visual contract, alongside existing Overview components.

### Deferred Ideas (OUT OF SCOPE)

> RA/files cleanup, overview-to-download tab renaming, scanner/learning work, provider work, media/card/hero changes, tests, and Storybook updates remain outside this pre-UAT phase.

## Phase Requirements

| ID | Description | Research Support |
|---|---|---|
| CONTEXT-73 | Reorganize only existing Game Details Overview metadata into the approved clear, responsive grouping without changing data, feature boundaries, or another Detail surface. | The scope maps to `GameDetails.vue`, `OverviewTab.vue`, `InfoGrid.vue`, `AgeRatingBadges.vue`, locale `rom.json` files, and the ROM-detail paragraph in the frontend architecture document. [VERIFIED: codebase grep] |

## Summary

The smallest safe implementation is an Overview feature-composite change. `GameDetails.vue` already derives every relevant existing payload from `currentRom` and passes the factual values into `OverviewTab`; it should continue to own data selection and should not gain fetches, mappings, or API-shape changes. `OverviewTab` should own the four group boundaries and the fact-row order, while `InfoGrid` continues to own empty-section omission and filterable chip destinations. [VERIFIED: codebase grep]

The only presentation behavior that crosses a focused child boundary is age-rating disclosure. `AgeRatingBadges` already resolves provider/manual rating logos, preserves category text in tooltip and `alt`, and uses a visible shield-and-text fallback after image load failure. Extend that same component with a presentation-only primary/additional partition and a native, localized disclosure control, without changing its resolver, provider calls, or source order. [VERIFIED: codebase grep]

No packages, backend changes, generated types, tests, stories, browser automation, fixtures, containers, or external services are needed. The planned pre-UAT proof is limited to typecheck, repository lint/format validation, production build, and an intentional diff inspection. [VERIFIED: 73-CONTEXT.md]

**Primary recommendation:** Use two ordered focused implementation plans. Wave 1 composes the existing Overview data and groups in `GameDetails.vue`, `OverviewTab.vue`, and `InfoGrid.vue`. Wave 2 depends on that completed composition and adds the self-contained age-rating disclosure, all locale copy, architecture documentation, and final static gate. Do not create a primitive, composable, test, or data-layer task. [VERIFIED: codebase grep]

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|---|---|---|---|
| Derive existing metadata fields and localized labels | Frontend server / client view composition | API / Backend | `GameDetails.vue` selects values from the already loaded `currentRom`; no request or schema change is required. [VERIFIED: codebase grep] |
| Arrange Overview metadata groups and fact rows | Browser / Client | none | `OverviewTab.vue` is the existing user-facing Overview presentation owner. [VERIFIED: codebase grep] |
| Render empty-safe filter chips | Browser / Client | Client routing | `InfoGrid.vue` filters empty sections and builds router-link search locations with the current platform constraint. [VERIFIED: codebase grep] |
| Resolve and disclose regional age-rating badges | Browser / Client | none | `AgeRatingBadges.vue` resolves badges from existing ROM metadata and owns logo fallback rendering. [VERIFIED: codebase grep] |
| Persist or mutate metadata | API / Backend | Database / Storage | Out of scope, and no existing metadata ownership or API shape may change. [VERIFIED: 73-CONTEXT.md] |

## Standard Stack

### Core

| Library / system | Version | Purpose | Why Standard |
|---|---:|---|---|
| Vue 3 | `^3.4.27` | Existing v2 SFC composition and reactivity | Already the project runtime and the implementation surface. [VERIFIED: frontend/package.json] |
| vue-i18n | `^11.1.10` | Localized group and disclosure strings | Existing `GameDetails` components use `useI18n`, and locale parity is enforced across 18 locales. [VERIFIED: frontend/package.json] [VERIFIED: codebase grep] |
| Existing ZA primitives and v2 tokens | repository-local | Buttons, icons, tooltips, layout, themes | The approved UI contract prohibits a new primitive and raw color literals. [VERIFIED: 73-UI-SPEC.md] |

### Supporting

| Library / system | Purpose | When to use |
|---|---|---|
| Vue Router | Preserve existing filter-chip links | Keep `InfoGrid` links, including platform-filter query behavior, unchanged. [VERIFIED: codebase grep] |
| `useBreakpoint` attribute contract | Responsive CSS | Use `html[data-bp~="..."]` selectors for Overview row stacking, never raw layout media queries. [CITED: .claude/skills/frontend-v2-input/SKILL.md] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|---|---|---|
| Focused feature-composite edits | New generic metadata primitive | Rejected because the contract prohibits a new primitive unless strictly necessary and all responsibilities are Game Details domain-specific. [VERIFIED: 73-UI-SPEC.md] |
| Existing route links and badge resolver | New metadata API/composable | Rejected because the current view already has all inputs and this phase forbids data/API changes. [VERIFIED: codebase grep] |

**Installation:** None. No external package is installed. [VERIFIED: 73-CONTEXT.md]

## Architecture Patterns

### System Architecture Diagram

```text
DetailedRom already loaded in GameDetails
  |
  +--> derived facts: revision, last played, PC release, player count, game modes
  +--> InfoGrid sections: genres/themes, company roles, franchises/collections
  +--> original ROM rating sources
  |
  v
OverviewTab (four conditional, labelled groups; unchanged unrelated sections)
  |                         |                                  |
  v                         v                                  v
fact rows              InfoGrid chips                    AgeRatingBadges
wide aligned rows      existing router links             visible primary + disclose control
stack/wrap below 900   omit empty sections               remaining source-ordered badges
```

The DOM order is the approved group order: Spielinformationen, Genre und Themen, Entwicklung und Spielwelt, Altersfreigaben; unrelated Overview sections retain their present ordering after the metadata composition. [VERIFIED: 73-UI-SPEC.md]

### Recommended Project Structure

```text
frontend/src/v2/
├── views/GameDetails.vue                         # retains existing data derivation and props
├── components/GameDetails/OverviewTab.vue        # owns conditional group composition and responsive rows
├── components/GameDetails/InfoGrid.vue           # owns section/chip rendering and filter links
└── components/GameDetails/AgeRatingBadges.vue    # owns badge resolution, fallback, and disclosure
frontend/src/locales/*/rom.json                   # group/disclosure strings in all 18 locales
docs/FRONTEND_ARCHITECTURE.md                      # current Game Details ownership description
```

### Pattern 1: Data stays at the existing entry boundary

**What:** Keep all `DetailedRom` extraction in `GameDetails.vue`, passing only existing values or a narrow, already-derived section structure into `OverviewTab`. [VERIFIED: codebase grep]

**When to use:** For every field in the four approved groups. It prevents a presentation refactor from changing API ownership or creating a duplicate resolver. [VERIFIED: 73-CONTEXT.md]

**Example:**

```ts
// Existing pattern, frontend/src/v2/views/GameDetails.vue
const playerCount = computed<string | null>(() => {
  const pc = currentRom.value?.metadatum?.player_count;
  return pc ? pc.trim() : null;
});
```

### Pattern 2: Empty-safe, role-preserving presentation sections

**What:** Use conditional groups and keep each existing company role as its own labelled section. `InfoGrid` already drops a section when `items.length === 0`; preserve that behavior instead of manufacturing placeholders or joining roles. [VERIFIED: codebase grep]

**When to use:** Genres/themes, developer, publishers, other companies, franchises, and collections. [VERIFIED: 73-UI-SPEC.md]

### Pattern 3: CSS attribute breakpoints and natural wrapping

**What:** Wide facts remain a two-column label-value row. At the existing `detail-stacked` transition below 900px, CSS changes only layout so label then value stay in the same DOM order; chips and badges use flex wrapping and `min-width: 0` to avoid overflow. [VERIFIED: 73-UI-SPEC.md] [CITED: .claude/skills/frontend-v2-input/SKILL.md]

**When to use:** Every mutable Overview layout rule. Reuse `--r-row-pad` for phone gutters and existing tokenized spacing. [CITED: .claude/skills/frontend-v2-input/SKILL.md]

### Pattern 4: Native disclosure for supplemental rating badges

**What:** After the existing resolver has produced its final stable-deduplicated source-order `badges` array, render `badges.slice(0, 2)` as the visible primary set and use `badges.slice(2)` only as the mount-gated additional set. Render the additional list only after a localized existing-primitive button toggles a reactive boolean and exposes its state with `aria-expanded`; native button activation keeps mouse, touch, keyboard, and gamepad behavior. [CITED: .claude/skills/frontend-v2-input/SKILL.md]

**When to use:** Only when the resolved list contains ratings outside the selected primary subset. Preserve `ZATooltip`, `alt`, and failed-image fallback for both subsets. [VERIFIED: 73-UI-SPEC.md] [VERIFIED: codebase grep]

### Anti-Patterns to Avoid

- **Move resolver logic into `OverviewTab`:** It duplicates `GameDetails` data selection or `AgeRatingBadges` resolver behavior and risks changing data ownership. [VERIFIED: codebase grep]
- **Merge developer, publisher, porting, or supporting company names:** It violates role preservation and loses existing labels. [VERIFIED: 73-UI-SPEC.md]
- **Use raw layout `@media`, a local phone gutter, raw HTML controls, or color literals:** Existing v2 rules require breakpoint attributes, `--r-row-pad`, ZA primitives where applicable, and semantic tokens. [CITED: .claude/skills/frontend-v2-input/SKILL.md] [CITED: .claude/skills/frontend-v2-components/SKILL.md] [CITED: .claude/skills/frontend-v2-theming/SKILL.md]
- **Hide focusable disclosure content with CSS:** Mount-gate the additional badges so hidden controls cannot remain in focus order. [CITED: .claude/skills/frontend-v2-input/SKILL.md]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---|---|---|---|
| Filter navigation | New click handler or filter serializer | Existing `InfoGrid` `router-link` and `searchLocation` | It retains deep-link, new-tab, keyboard, and current-platform behavior. [VERIFIED: codebase grep] |
| Rating provider matching / icon fallback | Another category-to-icon resolver | Existing `AgeRatingBadges` resolver and fallback | It already combines manual, IGDB, and ScreenScraper sources and handles failed images visibly. [VERIFIED: codebase grep] |
| Responsive breakpoints | Component-specific raw media-query system | Existing `data-bp` CSS contract | It is the project-wide viewport source and carries the detail stacked state. [CITED: .claude/skills/frontend-v2-input/SKILL.md] [VERIFIED: codebase grep] |
| New generic UI control | New primitive or raw button | Existing `ZABtn` | The disclosure is feature-specific and `ZABtn` is already used in `OverviewTab`. [VERIFIED: codebase grep] |

**Key insight:** This phase is a composition change, not metadata processing; retain the existing owners and reshape only their DOM grouping. [VERIFIED: 73-CONTEXT.md]

## Current Data Source and Composition Inventory

| Approved group | Existing source | Current renderer | Required smallest change |
|---|---|---|---|
| Spielinformationen | `revision`, `rom_user.last_played`, `metadatum.pc_release_date`, `metadatum.player_count`, and `metadatum.game_modes` | `OverviewTab` already renders all except `game_modes`; `PlayerCountBadge` owns player badge semantics. [VERIFIED: codebase grep] | Move existing facts into a conditional group and add the already generated `game_modes` values as an empty-safe labelled fact row. [VERIFIED: frontend/src/__generated__/models/RomMetadataSchema.ts] |
| Genre und Themen | `metadatum.genre_options`, `metadatum.theme_options` | `GameDetails` builds `InfoGridSection` records with `genres`/`themes` filters. [VERIFIED: codebase grep] | Retain the two filterable sections together under one group heading. |
| Entwicklung und Spielwelt | `company_roles`, `franchises`, `collections` | `GameDetails` derives separate developer, publisher, other-company, franchise, and collection sections. [VERIFIED: codebase grep] | Retain each role's existing label and source order under one group heading. |
| Altersfreigaben | `metadatum.age_ratings`, `igdb_metadata.age_ratings`, `ss_metadata.age_ratings` | `AgeRatingBadges` resolves images/category text and falls back visibly. [VERIFIED: codebase grep] | Add only display partition/disclosure, without changing resolution or association. |

`RomMetadataSchema` exposes `game_modes` as an existing array, but `GameDetails.vue` does not currently derive it for `OverviewTab`; passing it is a presentation wiring change, not an API change. [VERIFIED: frontend/src/__generated__/models/RomMetadataSchema.ts] [VERIFIED: codebase grep]

## Responsive and Accessibility Contract

- At `>= 900px`, preserve the Game Details two-column page frame and make the facts inside a populated group aligned label-value rows. [VERIFIED: 73-UI-SPEC.md]
- Below the existing 900px `detail-stacked` boundary, preserve DOM/group/field order and stack a row label before its value when space is insufficient. The existing `gameDetails.css` already switches the page to a one-column lower-content flow at that boundary. [VERIFIED: codebase grep]
- At `< 600px`, use the inherited `--r-row-pad`, natural `flex-wrap`, and `min-width: 0`; do not add a competing local gutter, horizontal overflow, clipped value, or hidden focus target. [VERIFIED: 73-UI-SPEC.md] [CITED: .claude/skills/frontend-v2-input/SKILL.md]
- Group headings are non-interactive. Existing chip links retain natural focus order. The additional-ratings disclosure comes before only the badges it reveals and must provide a localized accessible name plus `aria-expanded`. [VERIFIED: 73-UI-SPEC.md]
- Existing tooltips, logo `alt` text, shield/text failure fallback, and normal native activation must apply unchanged to both initially visible and disclosed ratings. [VERIFIED: codebase grep] [VERIFIED: 73-UI-SPEC.md]

## Common Pitfalls

### Pitfall 1: Accidentally changing metadata semantics while rearranging it

**What goes wrong:** A new view-local mapping merges company roles, reorders chips, filters ratings, or changes API-derived labels. [VERIFIED: 73-UI-SPEC.md]

**How to avoid:** Reuse existing `overviewSections`, `InfoGrid`, and the `AgeRatingBadges` resolver. Limit new data wiring to the existing `game_modes` array. [VERIFIED: codebase grep]

### Pitfall 2: Disclosure loses ratings or accessibility

**What goes wrong:** The visual cap is applied before the resolver/deduplication or hidden nodes remain focusable. [VERIFIED: codebase grep]

**How to avoid:** Partition the final resolved badge list as `badges.slice(0, 2)` and `badges.slice(2)` in source order, mount-gate additional badges, and retain the same badge markup/fallback for both lists. [CITED: .claude/skills/frontend-v2-input/SKILL.md]

### Pitfall 3: Mobile repair conflicts with the v2 breakpoint system

**What goes wrong:** A raw `@media` block or fixed narrow-screen padding diverges from the detail transition and causes overlap or page overflow. [CITED: .claude/skills/frontend-v2-input/SKILL.md]

**How to avoid:** Use `html[data-bp~="detail-stacked"]` and `html[data-bp~="xs"]` selectors, `--r-row-pad`, wrapping, and `min-width: 0`. [CITED: .claude/skills/frontend-v2-input/SKILL.md]

### Pitfall 4: Locale drift

**What goes wrong:** New group/disclosure labels exist only in one locale or keys are unsorted. [CITED: .claude/skills/frontend-i18n/SKILL.md]

**How to avoid:** Add every necessary `rom.json` key in `en_US` and all 17 peer locales, use each locale's established terminology, then run the two locale validators only if locale files change. [CITED: .claude/skills/frontend-i18n/SKILL.md]

## State of the Art

| Old approach | Current approach | Impact |
|---|---|---|
| Flat factual rows plus a separate category grid | Conditional labelled groups composed from existing fact rows and existing InfoGrid sections | The phase improves scanability without adding data sources or changing feature ownership. [VERIFIED: codebase grep] [VERIFIED: 73-UI-SPEC.md] |
| All resolved rating badges rendered as one list | Primary badges plus conditional supplemental disclosure | Long regional lists can be reduced visually while retained in the DOM only when intentionally expanded. [VERIFIED: 73-UI-SPEC.md] |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|---|---|---|
| A1 | The primary-rating subset is exactly the first two items of the final deduplicated source-order list, without an API field. | Pattern 4, Resolved Rating Disclosure Rule | Applied before final deduplication, it could hide or alter regional rating semantics. [VERIFIED: approved revision instruction] |

## Resolved Rating Disclosure Rule

**RESOLVED:** The visible primary set is exactly `badges.slice(0, 2)`, evaluated only after the existing final stable first-occurrence deduplication has produced `badges`. `badges.slice(2)` is supplemental and is mounted only after the localized disclosure action expands it. This is a presentation-only rule: it does not cap raw inputs, reorder categories, alter provider/manual resolution, or change the regional/category association. [VERIFIED: approved revision instruction] [VERIFIED: 73-PATTERNS.md]

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|---|---|---|---|
| Node.js | Typecheck and production build | ✓ | `v24.19.0` | None required. [VERIFIED: local environment] |
| npm | Frontend commands | ✓ | `11.17.0` | None required. [VERIFIED: local environment] |
| Trunk | Repository lint/format validation | ✓ | `1.25.0` | None required. [VERIFIED: local environment] |

**Missing dependencies with no fallback:** None. [VERIFIED: local environment]

## Validation Architecture

The phase context explicitly forbids pre-UAT tests, stories, browser automation, providers, test data, containers, and a separate UAT server. Therefore this is a static validation gate only; do not create or run test files in this phase. [VERIFIED: 73-CONTEXT.md]

### Test Framework

| Property | Value |
|---|---|
| Framework | No pre-UAT test execution for this phase. [VERIFIED: 73-CONTEXT.md] |
| Config file | Existing Vitest configuration is deliberately out of this phase's validation path. [VERIFIED: 73-CONTEXT.md] |
| Quick run command | `cd frontend && npm run typecheck` [VERIFIED: frontend/package.json] |
| Full suite command | Not permitted before live UAT. [VERIFIED: 73-CONTEXT.md] |

### Phase Requirements → Validation Map

| Req ID | Behavior | Validation Type | Automated Command | File Exists? |
|---|---|---|---|---|
| CONTEXT-73 | Existing Overview data remains typed after component/prop regrouping. | Static typecheck | `cd frontend && npm run typecheck` | ✅ existing command. [VERIFIED: frontend/package.json] |
| CONTEXT-73 | Tokens, CSS, Vue, and locale edits meet repository formatting/lint checks. | Static lint/format | `trunk fmt && trunk check` | ✅ existing repository command. [VERIFIED: CLAUDE.md] |
| CONTEXT-73 | Production bundle compiles the changed v2 surface. | Production build | `cd frontend && npm run build` | ✅ existing command. [VERIFIED: frontend/package.json] |
| CONTEXT-73 | Every `rom.json` namespace has the new keys and matches the en_US source key set. | Locale parity | `python3 frontend/src/locales/check_i18n_locales.py` | ✅ existing command. [VERIFIED: .claude/skills/frontend-i18n/SKILL.md] |
| CONTEXT-73 | Every modified locale namespace preserves lexical key order. | Locale key order | `python3 frontend/src/locales/check_i18n_sorted.py` | ✅ existing command. [VERIFIED: .claude/skills/frontend-i18n/SKILL.md] |
| CONTEXT-73 | Scope stays Overview-only, no forbidden code/tests/services are introduced. | Intentional review | `git diff --check && git diff -- frontend/src/v2/views/GameDetails.vue frontend/src/v2/components/GameDetails frontend/src/locales docs/FRONTEND_ARCHITECTURE.md` | ✅ repository tooling. [VERIFIED: 73-CONTEXT.md] |

### Sampling Rate

- **Per task commit:** Run the six permitted static checks above after all planned changes, not browser or test commands. The two locale scripts are static locale validators, not a test suite, and are allowed before UAT. [VERIFIED: .claude/skills/frontend-i18n/SKILL.md] [VERIFIED: approved revision instruction]
- **Per wave merge:** Inspect the final scoped diff for scope-fence compliance and documentation accuracy. [VERIFIED: AGENTS.md]
- **Phase gate:** Root performs the browser UAT on the job branch after this static gate. [VERIFIED: 73-CONTEXT.md]

### Wave 0 Gaps

None. Creating tests, Storybook stories, browser automation, fixtures, or test infrastructure is explicitly out of scope before live UAT. [VERIFIED: 73-CONTEXT.md]

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---|---|---|
| V2 Authentication | No | The phase adds no authentication path. [VERIFIED: 73-CONTEXT.md] |
| V3 Session Management | No | The phase adds no session behavior. [VERIFIED: 73-CONTEXT.md] |
| V4 Access Control | No | It retains existing accessible filter links and makes no authorization request. [VERIFIED: codebase grep] |
| V5 Input Validation | No new input | Disclosure uses local UI state only; no user data is submitted. [VERIFIED: 73-CONTEXT.md] |
| V6 Cryptography | No | No cryptographic behavior is in scope. [VERIFIED: 73-CONTEXT.md] |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---|---|---|
| Misleading or inaccessible hidden rating content | Tampering / Denial of service to assistive interaction | Preserve native semantic control, `aria-expanded`, source order, and mount-gated supplemental badges. [VERIFIED: 73-UI-SPEC.md] |
| Unsafe external link construction | Spoofing | Do not modify existing router-link filter or existing provider-link behavior. [VERIFIED: codebase grep] |

## Sources

### Primary (HIGH confidence)

- [73-CONTEXT.md](73-CONTEXT.md) - locked scope, boundaries, validation restrictions, and approved behavior.
- [73-UI-SPEC.md](73-UI-SPEC.md) - composition, rating disclosure, responsive, token, and documentation contract.
- [GameDetails.vue](../../../frontend/src/v2/views/GameDetails.vue) - existing metadata derivation and Overview props.
- [OverviewTab.vue](../../../frontend/src/v2/components/GameDetails/OverviewTab.vue) - present Overview order, fact rows, and responsive CSS ownership.
- [InfoGrid.vue](../../../frontend/src/v2/components/GameDetails/InfoGrid.vue) - chip filtering and empty-section behavior.
- [AgeRatingBadges.vue](../../../frontend/src/v2/components/GameDetails/AgeRatingBadges.vue) - rating resolution, accessibility text, and failed-image fallback.
- [FRONTEND_ARCHITECTURE.md](../../../docs/FRONTEND_ARCHITECTURE.md) - present Game Details ownership description.

### Secondary (MEDIUM confidence)

- [.claude/skills/frontend-v2-input/SKILL.md](../../../.claude/skills/frontend-v2-input/SKILL.md) - mandatory responsive and universal-input conventions.
- [.claude/skills/frontend-i18n/SKILL.md](../../../.claude/skills/frontend-i18n/SKILL.md) - locale parity and validator requirements.
- [.claude/skills/frontend-v2-components/SKILL.md](../../../.claude/skills/frontend-v2-components/SKILL.md) and [.claude/skills/frontend-v2-theming/SKILL.md](../../../.claude/skills/frontend-v2-theming/SKILL.md) - component-tier and token rules.

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH, existing project packages and local conventions only. [VERIFIED: frontend/package.json]
- Architecture: HIGH, all affected ownership and data paths are present in the checked-in v2 code. [VERIFIED: codebase grep]
- Pitfalls: HIGH, derived from locked UI contract and repository v2 rules; the primary-rating split is resolved as the final-list `slice(0, 2)` presentation rule. [VERIFIED: 73-PATTERNS.md] [VERIFIED: approved revision instruction]

**Research date:** 2026-12-13
**Valid until:** 2027-01-12, unless the Phase 73 contract or focused components change. [ASSUMED]
