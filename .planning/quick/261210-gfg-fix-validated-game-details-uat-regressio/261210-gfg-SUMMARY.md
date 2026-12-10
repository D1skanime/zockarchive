---
quick_id: 261210-gfg
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
status: complete
created: 2026-12-10
---

# Game Details UAT regression repair summary

## Implemented correction

- Hero support clearance now derives from the scaled cover and scaled Hero-logo
  frame tokens. It remains CSS flow geometry and adds no DOM measurement.
- The Hero head and header use border-box sizing at the tablet two-column
  boundary. The support rail constrains metric content, and its ten compact
  rating controls use 2px hit padding so they fit the 220px tablet rail.
- The root owns `--r-nav-scale` and the resulting `--r-nav-h` at the existing
  height-qualified wide tiers. AppNav, brand, tabs, user control, scanning
  pill, AppLayout reservation, and overlay offsets consume that contract on
  every route.
- The overview screenshot grid reads a page-owned inherited column token,
  changing from three to four columns on the existing wide tier.
- `docs/FRONTEND_ARCHITECTURE.md` now documents global navigation scaling and
  token-derived support clearance.

## Validation

- `frontend npm run typecheck`: passed.
- Scoped `trunk check` for all changed frontend and architecture files:
  passed after formatter autofixes.
- `frontend npm run build`: passed. Existing build warnings remain for legacy
  `:deep` syntax, large chunks, and a third-party PDF dependency's `eval`.
- `git diff --check`: passed.
- No tests were added, modified, or run.

## Browser evidence and renewed UAT requirement

The local browser could reach `http://127.0.0.1:3100`, but a fresh local
browser context redirected `/rom/25` to `/login?next=/rom/25`; no authenticated
Game Details DOM or library data was available to this agent. No credentials,
catalog data, or browser session were changed. A DOM probe on the loaded local
application verified the root navigation reservation at 2560x1440 as
`124.797px` (1.2 scale) and at 3440x1440 as `176.797px` (1.7 scale).

The required authenticated DOM measurement and hit-test matrix for ROM 25,
including cover-bottom versus support controls, tablet `scrollWidth`, all
Hero/logo variants, and gallery columns, remains for the next human live UAT.
This summary deliberately does not infer those measurements from source CSS.
