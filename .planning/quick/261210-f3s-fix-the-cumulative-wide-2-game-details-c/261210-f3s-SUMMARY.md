---
quick_id: 261210-f3s
status: complete
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
---

# Quick Summary: Fix the cumulative wide-2 Game Details content frame

## Completed

- Reassigned `--r-det-frame-max-w` in the cumulative wide-2 rule using the
  existing central frame base-width and active scale token.
- Documented the cumulative-tier frame ownership in code and frontend
  architecture documentation.

## Verification

- Passed: `npm run typecheck`.
- Passed: scoped `trunk check` for the changed CSS and architecture document.
- Passed: `npm run build`, with existing project warnings for `:deep`, large
  chunks, and `vue3-pdf-app` direct `eval`.
- Local browser CSS inspection at 3440x1440 with `wide-1 wide-2 tall` active
  resolved scale `1.7` and a 3400px detail frame.
- The local protected detail route could not authenticate because no E2E user
  is provisioned in the running dev environment. No credentials, data, or
  external services were changed; human UAT remains the route-interaction
  check.
- No tests or test suites were run.
