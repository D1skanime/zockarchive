# Phase 66: ZA: Heldenbild auf der Spielseite, Fokus und Kopf neu anordnen - Context

**Gathered:** 2026-12-09
**Status:** Ready for planning
**Mode:** Autonomous, using the locked design decisions from job 261209-ffff

<domain>
## Phase Boundary

Make the v2 game-detail head preserve the selected Hero artwork's composition
at desktop and mobile breakpoints, persist an editor-controlled focal point per
owned Hero medium, and restore the durable two-column detail layout: cover and
supporting game information on the left, header, tabs, and tab content on the
right. The work includes only the related hero/media contract, visual layout,
documentation, and pre-UAT static verification.

</domain>

<decisions>
## Implementation Decisions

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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Approved visual contract
- `/home/d1sk/ki-run/tasks/assets/za-20261209-kopf-entwurf.html` - approved
  interactive target for stage geometry, focus, cover, and desktop columns.

### Existing implementation and architecture
- `frontend/src/v2/components/GameDetails/GameHeroBanner.vue` - current media
  renderer and masks to replace.
- `frontend/src/v2/components/GameDetails/GameHeroHead.vue` - current Hero head
  composition and cover geometry.
- `frontend/src/v2/components/GameDetails/GameHeader.vue` - header controls and
  local contrast treatment.
- `frontend/src/v2/views/GameDetails.vue` - detail composition and tab/content
  ownership.
- `frontend/src/v2/views/gameDetails.css` - page geometry, background overlap,
  and mobile rules.
- `docs/FRONTEND_ARCHITECTURE.md` - documented v2 GameDetails and Hero contract.
- `docs/BACKEND_ARCHITECTURE.md` - owned-media persistence and API layers.
- `.planning/phases/62-za-heroes-kontrollierter-medienimport-und-launchbox-zuordnun/62-CONTEXT.md`
  - existing Hero lifecycle decisions that this phase refines.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- The owned-media model, active Hero URL, role-aware media tab, generated schema,
  and protected mutation infrastructure already support Hero selection and
  authorization.
- `GameHeroBanner`, `GameHeroHead`, `GameHeader`, `CoverColumn`, and the detail
  tab composites form the active v2 presentation boundary.
- `@/v2/lib` supplies the base controls and tokens required for new visible UI.

### Established Patterns
- Backend owns durable response contracts; frontend generated types follow API
  schema changes.
- Game-details tabs use a URL-persisted active tab and responsive v2 breakpoint
  attributes.
- Static and animated owned Hero media already share a decorative, reduced-motion
  aware renderer.

### Integration Points
- ORM model, Alembic migration, response schema, protected media endpoint, and
  generated frontend type expose focal persistence.
- Hero subtab preview and GameHeroBanner consume the focal data.
- GameDetails composition owns desktop columns and the right-column tab row.

</code_context>

<specifics>
## Specific Ideas

- UAT compares games 22 Baldur's Gate 3, 24 Cyberpunk 2077, 25 Diablo IV, and
  1 Kirby's Dream Land at 1366, 1920, 2560, and 3440 widths.
- The causes to remove individually are the lower page gradients, the former
  wide header radial backdrop, the Hero mask, and the navigation background.
- The visible target deliberately matches the supplied interactive design;
  differences forced by real data such as very long titles, square covers, or
  video media must be named in the final report.

</specifics>

<deferred>
## Deferred Ideas

- Automatic focal-point detection is intentionally deferred; the nullable
  persisted fields reserve its future integration point.
- Tests and Storybook coverage for focus behavior and stage math wait for an
  explicit post-UAT instruction.

</deferred>

---

*Phase: 66-za-heldenbild-auf-der-spielseite-fokus-und-kopf-neu-anordnen*
*Context gathered: 2026-12-09*
