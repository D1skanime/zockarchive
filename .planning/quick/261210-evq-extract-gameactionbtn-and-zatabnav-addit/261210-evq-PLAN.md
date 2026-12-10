---
quick_id: 261210-evq
status: complete
job_id: 261210-cd9d
phase_dir: .planning/phases/67-za-spielkopf-auf-tablet-und-mobil-reiterzeile-und-navigation
---

# Quick Plan: Restore component size limits without changing UI behavior

## Scope

Extract the phase-owned CSS scaling contracts from `GameActionBtn.vue` and
`ZATabNav.vue` into focused sibling style modules. Keep templates, public APIs,
DOM order, and token consumption unchanged.

## Tasks

1. Move GameActionBtn's size ladder, labelled-pill sizing, and multi-status
   scale rules to a sibling stylesheet imported by the component.
2. Move ZATabNav's underlined size ladder to a sibling stylesheet imported by
   the primitive.
3. Document the ownership boundary, record the Quick task in STATE.md, verify
   both parent component line counts, and run only typecheck, lint, and build.

## Done

`GameActionBtn.vue` is at or below 763 lines, `ZATabNav.vue` is at or below
450 lines, and their extracted CSS preserves the existing scale variables and
selectors exactly.
