---
quick_id: 261209-ib9
job_id: 261209-ffff
status: complete
scope: hero-action-clearance-mobile-fade-no-hero-background
---

# Quick Task 261209-ib9 Summary

The Hero header now keeps its action ribbon inside the stage clearance,
mobile Hero media fills the short stage without letterboxing, and the local
contrast field is limited to headers that actually overlay Hero artwork.

## Implementation

- Anchored the Hero header content 28 px above the stage boundary and compacted
  only the `lg` Hero logo and action spacing so the action row remains clear of
  the tab row at 1366 px.
- Applied the lower fade to both Hero layers and made mobile foreground media
  cover the stage, removing transparent top and bottom letterbox areas while
  retaining focus-position rendering.
- Scoped the radial contrast field to the Hero header modifier. No-Hero ROMs
  therefore keep the continuous page background behind the cover column.

## Abweichungen vom Zielbild

1. **Action and tab clearance:** addressed by the 28 px stage inset and
   compact `lg` Hero header. Static inspection confirms the action content is
   anchored inside the stage; authenticated browser measurement at 1366x768
   and 1920x1080 is delegated to the orchestrator.
2. **Mobile Hero bands:** addressed by making the foreground cover the mobile
   stage and fading both foreground and blurred backdrop at the same lower
   boundary. The 390x844 visual check is delegated to the orchestrator.
3. **Kirby no-Hero contrast rectangle:** addressed by rendering the contrast
   field only for Hero headers. The 1920 px visual check is delegated to the
   orchestrator.

## Verification

- `npm run typecheck` passed.
- `npm run build` passed, with existing Lightning CSS `:deep`, dependency
  `eval`, and bundle-size warnings.
- Targeted `trunk check` passed for the three changed Hero components.
- `git diff --check` passed.
- No tests or test suites were created or run.
- Browser interaction was intentionally delegated to the coordinating agent,
  which owns the existing authenticated local Dev session. This executor did
  not create a browser harness, alter Dev credentials, data, media, services,
  Docker resources, or providers.

## Documentation

No architecture document changed. Component ownership, public APIs,
permissions, persistence, and data flow are unchanged by this local layout
correction.

## Self-Check: PASSED

- Product component changes and this quick-task summary exist in the working
  tree and are staged with the planning-state entry in the scoped commit.
