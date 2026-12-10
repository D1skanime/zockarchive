---
quick_id: 261210-gfg
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
title: Repair validated Game Details UAT layout regressions
status: planned
created: 2026-12-10
---

# Repair validated Game Details UAT layout regressions

## Findings and causes

The live UAT found four concrete regressions in the completed Game Details
responsive work. The Hero support clearance still used the unscaled cover
height, so large tiers could paint and hit-test support controls underneath the
cover. The Hero head had an unconstrained intrinsic-width path at the tablet
two-column tier, and the support metric editors retained their desktop width.
The AppNav frame widened correctly but its local sizes did not consume a global
wide-tier scale. Finally, the overview screenshot grid did not reliably win
against its component-scoped three-column declaration at the large tier.

## Execution

1. Keep all cover and Hero placement in CSS flow. Reuse the existing scaled
   detail-cover token for the Hero support clearance, constrain the Hero head
   and its action/header descendants to the frame at the tablet two-column
   tier, and make the support metrics fit their fixed support column without
   hiding actions or tabs. No DOM measurement or JavaScript geometry may be
   introduced.
2. Give the global navigation one local scale variable set by the existing
   height-qualified wide breakpoint tokens. Apply it to the navigation height,
   branding, primary tab control, and user action dimensions so every route
   keeps its shared frame and scales at 2560x1440 and 3440x1440.
3. Make the Game Details overview gallery choose four columns at the existing
   wide tiers using the page-owned scale/frame contract. Update architecture
   documentation for the global navigation scale and responsive detail
   geometry. Inspect the named DOM geometry and hit targets in the available
   local browser without changing data or contacting external services.
4. Run only allowed static checks (typecheck, scoped Trunk, production build,
   whitespace/diff inspection). Do not create, alter, or run tests. Record
   exact measured browser evidence or any authenticated-browser limitation in
   the summary, update STATE, and commit the scoped correction atomically.

## Acceptance criteria

- Large-tier support controls start after the scaled cover and are never the
  hit-test target of the cover.
- At tablet landscape the document `scrollWidth` equals `clientWidth`, while
  all header actions and tabs remain reachable and support metrics stay inside
  the cover column.
- AppNav's frame and chrome use the same large-tier scale on all routes.
- The overview gallery has four columns when a large tier is active.
- No test suite is started before renewed human UAT.
