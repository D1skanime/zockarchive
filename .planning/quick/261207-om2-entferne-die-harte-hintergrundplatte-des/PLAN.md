---
id: 261207-om2
status: in-progress
type: quick
branch: ki/za-261207-60f7
base_head: 4cbd25c39cdc4e8e445b5e5c21c37add5eacfa7c
---

# Remove the hard Hero-header background plate

## Goal

Remove the remaining opaque rectangular surface from the shared game header
when an active Hero is behind it. Preserve the existing Hero media alpha mask,
header layout, content, and all media behavior. Root performs the renewed
desktop and mobile browser UAT on port 3100 after the quick gate.

## Scope and locked constraints

- The accepted Hero media mask, German 10-MiB upload feedback, automatic
  animated import, outcome dialog, provider admission, quota behavior, media
  inventory, active selections, and background placements are out of scope.
- `GameHeader.vue` currently paints the visible rectangle through the base
  `.r-v2-det-header` desktop gradient. The correction is only for an active
  Hero header, must not introduce a separate layout, and must preserve the
  no-Hero appearance where it is needed.
- The title, active logo, metadata, version controls, and actions remain in
  the shared Hero head. Their readability may use local text shadow or a
  small alpha-only scrim, never a wide opaque plate.
- Use existing v2 tokens and responsive breakpoint attributes. Do not add
  color literals, media/provider/upload changes, tests, browser automation,
  Docker resources, provider calls, imports, regressions, merges, or releases.

## Execution plan

1. **Condition the shared header backdrop on an active Hero and make it soft.**
   - Files: `frontend/src/v2/components/GameDetails/GameHeader.vue` and
     `docs/FRONTEND_ARCHITECTURE.md`.
   - Derive a boolean from the existing detailed ROM Hero state and apply a
     scoped modifier only while an active Hero content URL is present. Keep
     the current base background for games without a Hero.
   - For the Hero-active modifier, remove the desktop full-width
     `--r-color-bg`-starting gradient which creates the opaque rectangular
     plate. Preserve the header dimensions and existing mobile composition;
     use transparent/token-based local contrast treatment that fades at its
     perimeter and lower edge rather than masking or replacing the Hero media
     layer. Keep title/logo/actions above the media and retain readable focus,
     text, and icon contrast without a card-like surface.
   - Update the Game Details architecture description to distinguish the Hero
     media alpha mask from the Hero-active header's local, non-opaque content
     contrast treatment and state that no-Hero headers keep their normal
     backdrop.
   - Inspect the final scoped CSS to ensure the modifier cannot affect an
     inactive/missing/failed Hero, desktop and `sm-and-down` rules use only
     existing breakpoint mechanisms, and no current media assignment or
     placement code is touched.

2. **Run the permitted quick gate and hand the visual verification to Root.**
   - Files: `.planning/quick/261207-om2-entferne-die-harte-hintergrundplatte-des/SUMMARY.md`
     and `.planning/STATE.md`.
   - Review the final diff and repository line limits; run frontend typecheck
     and build only, provided they do not execute tests. Do not run test suites
     or browser automation.
   - Record exact check results and a waiting-for-UAT handoff. Root checks
     `http://127.0.0.1:3100` at desktop and mobile that the common Hero head
     no longer forms a hard black rectangle, that local title/logo/action
     contrast remains readable, and that a no-Hero game retains its existing
     header rendering. Do not claim that browser UAT, regression, merge, push,
     or release passed.

## Acceptance

- With an active Hero, `.r-v2-det-header` has no opaque rectangular plate;
  header content remains readable over the already-masked Hero on desktop and
  mobile.
- Without an active Hero, the header retains its prior visual behavior.
- No Hero source/media selection, provider workflow, upload behavior, quota,
  placement, or content data changes.
- The quick task has a concise summary and STATE entry, and only permitted
  non-test static verification is recorded before Root UAT.
