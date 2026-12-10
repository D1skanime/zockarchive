# Phase 68: Soft wide Hero side transitions - Context

**Gathered:** 2026-12-10
**Status:** Ready for planning
**Mode:** Autonomous, visual and acceptance decisions are locked by job 261210-790b.
**Job binding:** `.planning/ki-run/261210-790b.json`

<domain>
## Phase Boundary

Restore soft side transitions at the actual visible edges of the focused,
contained Hero artwork when a height-qualified wide screen expands its stage to
the detail frame. Keep the soft lower transition into the independent
background. Do not alter selected media, production data, header frame,
navigation, logo, cover, tabs, support content, source aspect ratio, or focus
semantics.
</domain>

<decisions>
## Implementation Decisions

### Visible-media transition ownership
- The side fade must follow the measured sharp artwork, not the outer expanded
  stage, so a 3840 by 1240 contained Hero has no hard vertical edges at
  3440 by 1308.
- The existing intrinsic stage geometry remains the source of the actual
  renderable width. Do not stretch the asset, force a crop, or add logo
  measurement.
- Preserve the separate viewport-wide blurred backdrop and the lower fade into
  it, including focus position and static/WebM support.

### Responsive compatibility
- Correct the exact 3440 by 1308 regression and retain correct presentation at
  3440 by 1440, 2560 by 1440, 1920 by 1080, 1024 by 768, and 390 by 844.
- Preserve the height boundary at 1299/1300px and every existing frame,
  navigation, logo, cover, tab, button, and support layout contract.
- A missing or failed Hero reserves no Hero box.

### Validation and scope
- Before human UAT, run only typecheck, scoped lint/format checks, and the
  production build. Do not add or run tests, browser automation, screenshot
  harnesses, Docker, database, provider, or production-media actions.
- The human browser UAT is authoritative. It must include wide and differing
  aspect ratios, static and animated Hero media, focus, tabs/buttons, support
  ads, no-Hero behavior, and the 1299/1300px boundary.
- The learning-system job 261210-1714 is explicitly outside this phase.

### the agent's Discretion

Use the smallest existing v2 Hero geometry and CSS contract that associates the
side masks with the actual contained media. Keep tokens and components
centralized and document the resulting stable ownership.
</decisions>

<canonical_refs>
## Canonical References

- `/home/d1sk/ki-run/tasks/assets/za-20261209-kopf-entwurf-2.html` - approved
  Hero and background visual reference.
- `frontend/src/v2/components/GameDetails/GameHeroBanner.vue` - sharp Hero,
  backdrop, focus, static and WebM renderer.
- `frontend/src/v2/components/GameDetails/useHeroStageGeometry.ts` - intrinsic
  renderable Hero geometry and height cap.
- `frontend/src/v2/components/GameDetails/GameHeroHead.vue` - detail-frame
  composition boundary.
- `frontend/src/v2/views/gameDetails.css` - qualified wide-frame ownership.
- `docs/FRONTEND_ARCHITECTURE.md` - stable v2 architecture documentation.
</canonical_refs>

<code_context>
## Existing Code Insights

`GameHeroBanner` currently combines a lower fade with side masks on the outer
stage, but qualified wide screens make that stage as wide as the content frame
while its contained media remains intrinsically narrower. `useHeroStageGeometry`
already exposes the correct intrinsic width and height without participating in
logo layout. The backdrop is independently viewport-wide.
</code_context>

<specifics>
## Specific Ideas

The reproduced image is `OriginalHero25037e44a2a8654a21f3fa3e0214dcec.jpg`,
3840 by 1240, with focus 51.78% / 50.57%. At 3440 by 1308 the stage is 3400px
wide while the contained sharp art is about 1823px wide. Its visible edges must
fade softly instead of appearing as hard vertical lines.
</specifics>

<deferred>
## Deferred Ideas

New tests, Stories, browser automation, and any learning-system work are
deferred until human acceptance.
</deferred>
