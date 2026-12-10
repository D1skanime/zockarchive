---
quick_id: 261210-evq
status: complete
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
---

# Quick Summary: Restore component size limits without changing UI behavior

## Completed

- Moved GameActionBtn's token-backed size, labelled-pill, and multi-status
  scale rules to `gameActionScale.css`.
- Moved ZATabNav's token-backed underlined size ladder to `tabNavScale.css`.
- Kept the components' templates, public APIs, selectors, scale-token values,
  and interaction behavior unchanged.
- Documented the style-module ownership boundary in the frontend architecture.

## Verification

- `GameActionBtn.vue`: 641 lines, below the 763-line maximum.
- `ZATabNav.vue`: 430 lines, below the 450-line maximum.
- Passed: `npm run typecheck`.
- Passed: scoped `trunk check` for all changed source and documentation files.
- Passed: `npm run build`, with pre-existing project warnings for `:deep`,
  large chunks, and `vue3-pdf-app` direct `eval`.
- No tests or browser checks were run, as required before live UAT.
