---
quick_id: 261207-row
status: in-progress
type: quick
branch: ki/za-261207-60f7
base_head: 7f290652c
---

# Restore compact Game Details headers without an active Hero

## Goal

Keep the accepted Hero presentation unchanged while restoring the previous
content-sized Game Details header for ROMs with no active owned Hero.

## Confirmed cause

`GameHeroHead.vue` renders `.r-v2-det__game-head` for every details page, but
`GameHeroBanner.vue` renders no banner unless both active-Hero identifiers are
available. `gameDetails.css` currently applies its Hero-height reservation and
end alignment to that wrapper unconditionally, leaving a large empty space for
the normal no-Hero case.

## Guardrails

- Limit product work to `GameHeroHead.vue` and `gameDetails.css`.
- Reuse the same active-Hero condition already used by `GameHeader.vue`:
  `active_owned_hero_media_id` and `active_owned_hero_content_url` must both
  be present. Do not infer a Hero from artwork or other media roles.
- Do not alter Hero media, placements, provider selection, responsive breakpoints,
  header content, or no-Hero header styling beyond removing the accidental
  reserved Hero space.
- Do not add or run tests, browser automation, Docker resources, or provider
  requests before the new live UAT. Typecheck, production build, formatting,
  whitespace checks, and diff inspection remain permitted technical evidence.
- Update only this Quick task's `SUMMARY.md` and `.planning/STATE.md` in
  addition to the focused implementation. No architecture-document update is
  required because this restores a local layout modifier rather than changing a
  reusable UI contract.

## Execution plan

1. **Expose the Hero-active wrapper state.**
   - Files: `frontend/src/v2/components/GameDetails/GameHeroHead.vue`.
   - Derive `hasActiveHero` with the same two-field predicate as the existing
     `GameHeader` modifier, and conditionally add
     `r-v2-det__game-head--with-hero` to the wrapper. Keep `GameHeroBanner` and
     all forwarded props unchanged.
   - Done: the composition wrapper explicitly distinguishes a valid active Hero
     from a no-Hero ROM without making media-state assumptions from filenames,
     artwork, or stale owned-media entries.

2. **Scope reserved Hero geometry to the modifier.**
   - Files: `frontend/src/v2/views/gameDetails.css`.
   - Keep the wrapper's positioning, isolation, display, and overflow behavior
     available to both states. Move only the desktop and mobile `min-height` and
     `align-items: end` declarations under
     `.r-v2-det__game-head--with-hero`, including the existing small-screen
     breakpoint rule. Preserve the existing Hero dimensions verbatim when the
     modifier is present.
   - Done: Hero pages retain the approved shared Hero head geometry; no-Hero
     pages have no forced Hero-height reservation and return to content-driven
     header height on desktop and mobile.

3. **Record focused technical evidence and hand off for Root UAT.**
   - Files: `.planning/quick/261207-row-behebe-den-best-tigten-reviewbefund-min-/SUMMARY.md`,
     `.planning/STATE.md`.
   - Run frontend typecheck and production build only, plus format/whitespace
     and final-diff checks. Do not start Vitest or any full suite. Commit the
     focused implementation and Quick artifacts with a concise German message.
     Record that browser inspection remains Root's responsibility on port 3100:
     one active-Hero ROM and one ROM with no active Hero, each on desktop and
     mobile.
   - Done: build evidence, changed-file scope, no-test policy, and UAT handoff
     are recorded without claiming browser verification by the remote agent.

## Acceptance

- `.r-v2-det__game-head` reserves Hero height only if the current ROM has both
  an active Hero ID and active Hero content URL.
- Existing active-Hero desktop and mobile layouts keep their current height and
  bottom-aligned header content.
- ROMs without an active Hero have a compact, content-driven header with no
  blank Hero-sized region.
- No media data, provider behavior, tests, Docker resources, or browser
  automation are changed by this Quick task.
