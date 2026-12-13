# Phase 73: ZA: Übersicht-Metadaten nach freigegebenem Entwurf klar gruppieren - Context

**Gathered:** 2026-12-13
**Status:** Ready for planning
**Source:** Reconstructed approved chat decision for ki-run job 261213-26a4

<domain>
## Phase Boundary

Only the display and arrangement of existing metadata in the v2 Game Details
Overview tab changes. The result follows the approved "Klar gegliedert"
variant: calm, labelled groups that retain every existing value and adapt from
aligned desktop rows to a vertical tablet/mobile presentation. It must not
alter metadata ownership, mappings, loading, edit flows, the game header,
Hero, cover or logo placement, media management, other tabs, navigation,
buttons, downloads, providers, scanners, or database data.

</domain>

<decisions>
## Implementation Decisions

### Grouping and density
- Show existing fields only, grouped as Spielinformationen, Genre und Themen,
  Entwicklung und Spielwelt, and Altersfreigaben where each group has content.
- Keep platform-appropriate release information, player count, game modes, and
  other available base facts together under Spielinformationen.
- Keep genres and themes together as wrapping chips, with no overlap,
  truncation, or empty placeholders.
- Keep developers, publishers, other companies, franchises, and collections
  together without merging values or losing their distinct roles.

### Age ratings
- Keep all age-rating data and existing logo/fallback accessibility intact.
- Render the primary ratings together as a dedicated group.
- Progressively disclose further regional ratings when present so a long list
  does not overwhelm the Overview; disclosure must stay keyboard accessible.
- Do not delete ratings or change their regional/category association.

### Responsive contract
- Use aligned label-value rows on wide layouts.
- Retain the same semantic order on tablet and mobile, with fields stacking or
  wrapping naturally rather than clipping or overlapping.
- Reuse existing v2 primitives, typography, layout utilities, and tokens. Do
  not add a broad primitive refactor unless a missing small base component is
  strictly necessary.

### Scope fences and evidence
- Do not change the game head, Hero, cover, logo, background/transition,
  screenshots/artwork, media management, other tabs, navigation, buttons, or
  downloads. Do not rename tabs or introduce RA/files cleanup.
- Do not add tests, Storybook stories, browser automation, provider calls,
  test data, containers, or a separate UAT server before live UAT.
- Before UAT, run only TypeScript typecheck, relevant lint/format validation,
  and production build. Root performs the browser UAT on the job branch.

### the agent's Discretion
- Select the smallest composition boundary and exact responsive CSS mechanics
  that preserve the approved visual contract and existing API shapes.
- The referenced `tasks/assets/za-20261213-metadaten-entwurf.html` is absent
  from this checkout. The explicit approved description above is therefore the
  canonical visual contract, alongside existing Overview components.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/src/v2/views/GameDetails.vue` derives the existing detailed-ROM
  metadata and supplies overview sections.
- `OverviewTab.vue` owns Overview presentation, existing facts rows, and
  mounting of `InfoGrid` and `AgeRatingBadges`.
- `InfoGrid.vue` already omits empty sections and offers chips that can link to
  supported Gallery filters.
- `AgeRatingBadges.vue` preserves provider icons, alt text, tooltip text, and
  a visible text fallback for unresolved logos.

### Established Patterns
- v2 layout and visual styling use established primitives, Vuetify utilities,
  design tokens, and semantic rendering. Raw colour literals are forbidden.
- Visible groups disappear when their source values are absent.
- Responsive layout uses the v2 breakpoint contract and natural wrapping where
  that satisfies the content without changing focus order.

### Integration Points
- The change is limited to Game Details Overview composition and its focused
  components, plus the existing Game Details entry in
  `docs/FRONTEND_ARCHITECTURE.md`.

</code_context>

<specifics>
## Specific Ideas

The human selected only `overview('clear')` from the supplied design reference.
All other reference variants and media designs are excluded. Root will compare
an existing metadata-rich game and a metadata-sparse game at desktop, tablet,
and mobile widths. The UAT handoff must separately identify new/changed
Overview grouping and any visual-only component restructuring that must look
unchanged.

</specifics>

<deferred>
## Deferred Ideas

- RA/files cleanup, overview-to-download tab renaming, scanner/learning work,
  provider work, media/card/hero changes, tests, and Storybook updates remain
  outside this pre-UAT phase.

</deferred>
