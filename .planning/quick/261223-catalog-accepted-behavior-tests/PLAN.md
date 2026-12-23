---
id: 261223-catalog-accepted-behavior-tests
title: Add direct regression coverage for accepted catalog behavior
status: complete
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
---

# Plan

Root has accepted the metadata catalog live UAT. Add only direct tests for the
accepted behavior, without browser interaction, snapshots, or full suites.

## Classification and scope

- **TDD:** backend locale/value resolver, package export and re-import
  validation, and configured publisher signature verification. These are pure
  handler functions with explicit state and failure paths.
- **TDD:** frontend `resolveDescription` composable. It is the display adapter
  for the accepted local, catalog, provider priority contract.
- **Skip:** Vue view layout, buttons, dialogs, responsive CSS, and Storybook.
  This is ZockArchive, not Team4S, and the user explicitly excludes click and
  render tests. No new primitive or reusable basic UI component was introduced.

## Execution

1. Add backend tests for locale priorities including all supported UI locales,
   Chinese regional separation, explicit local hiding, package round-tripping,
   malformed package rejection, and trusted-signature failures.
2. Extend the direct frontend description-resolution tests for catalog display
   priority and Chinese regional separation.
3. Run only the new backend test files and the directly affected frontend test
   file. Run focused formatting/type checks, record results, and commit.
