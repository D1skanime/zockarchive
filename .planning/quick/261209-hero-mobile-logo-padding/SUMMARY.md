---
quick_id: 261209-hero-mobile-logo-padding
status: complete
date: 2026-12-09
---

# Restore mobile Hero logo padding

## Implementation

- Confirmed the review finding: the unguarded desktop Hero-with-logo selector
  had higher specificity than the `sm-and-down` stacked-header rule.
- Scoped the navigation-aware Hero logo padding to `html[data-bp~="md-and-up"]`.
  At `sm-and-down`, this selector no longer matches, so the existing
  `padding-top: var(--r-space-2)` and the lower-fade overlap margin both apply
  to the same mobile content lane.
- No tokens, dimensions, media, interaction behavior, tests, or unrelated
  header rules changed. The component-level comment remains accurate, and no
  broader architecture documentation changes are required for one breakpoint
  selector correction.

## Verification

- Static selector proof: `md-and-up` now exclusively owns the navigation
  offset; `sm-and-down` exclusively owns the 8px stacked-content padding.
- `npm run typecheck`, `npm run build`, `trunk check
  frontend/src/v2/components/GameDetails/GameHeroHead.vue`, and `git diff
  --check` passed. The build retained only pre-existing CSS/dependency and
  bundle-size warnings.
- No tests or test suites ran, as required before renewed Live-UAT.
- No agent-side browser inspection ran. The project-specific browser rule
  assigns browser verification to the human in the Dev environment; recheck
  ROM 25 with Hero and logo at 390x844, including the lower-fade overlap.
