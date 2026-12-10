# Phase 67: Game Details responsive head, tabs, and wide navigation - Context

**Gathered:** 2026-12-10
**Status:** Ready for planning
**Mode:** Autonomous, all visual and acceptance decisions are locked by the job request.
**Job ID:** `261210-cd9d`
**Job binding:** `.planning/ki-run/261210-cd9d.json` binds this job to `.planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation`.

<job_binding>
## Job Binding

This Phase 67 is the complete GSD discuss, plan, execute, and verify lifecycle
for ki-run job `261210-cd9d`. The committed job mapping above is the canonical
machine-readable association; this context records the same association so the
phase evidence remains self-identifying when read independently.
</job_binding>

<domain>
## Phase Boundary

Bring the v2 Game Details head, tab strip, neighbour navigation, and global navigation frame into conformance with the approved responsive reference. The work covers the seven specified viewports, Hero and no-Hero variants, native game logos, and the wide-screen scale tiers. It does not change library data, media, APIs, or runtime infrastructure.
</domain>

<decisions>
## Implementation Decisions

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
</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Approved visual contract
- `/home/d1sk/ki-run/tasks/assets/za-20261209-kopf-entwurf-2.html` - binding viewport switcher, rule text, and measurement reference.
- `frontend/src/v2/views/GameDetails.vue` - current Game Details composition.
- `frontend/src/v2/views/gameDetails.css` - detail layout and breakpoint ownership.

### Existing reusable components and tokens
- `frontend/src/v2/components/GameDetails/GameHeroHead.vue` - Hero, logo, cover and header composition.
- `frontend/src/v2/components/GameDetails/CoverColumn.vue` - CSS-owned logo frame and cover geometry.
- `frontend/src/v2/components/GameDetails/GameDetailTabRow.vue` - tab/neighbour row owner.
- `frontend/src/v2/components/GameDetails/PrevNextNav.vue` - accessible previous/next controls.
- `frontend/src/v2/components/AppShell/AppNav.vue` - global navigation content frame.
- `frontend/src/v2/tokens/index.ts` - central v2 sizing tokens.
- `docs/FRONTEND_ARCHITECTURE.md` - v2 layout and primitive architecture.
</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `ZATabNav` owns the existing tab controls; `PrevNextNav` owns route-safe neighbour navigation; `ZABtn` supplies accessible buttons.
- `GameHeroHead`, `CoverColumn`, and `GameHeader` already separate Hero-aware, logo-aware, and stacked structures.

### Established Patterns
- Responsive layout uses `html[data-bp]` attributes and shared tokens, not component-local layout media queries.
- The Hero stage and blurred continuation are already a dedicated component contract; logo frames are CSS geometry rather than runtime measurements.

### Integration Points
- `AppNav` is the global alignment owner, while Game Details owns its local scale application and tab/control placement.
</code_context>

<specifics>
## Specific Ideas

The approved reference is the visual source of truth. Preserve real logo aspect ratios inside fixed CSS frames, including tall Diablo IV logo 1777 and wide logo 1781.
</specifics>

<deferred>
## Deferred Ideas

Tests, Stories, browser automation, screenshots, and live-provider requests are deferred until the human has accepted the visual UAT.
</deferred>

---

*Phase: 67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation*
*Context gathered: 2026-12-10*
