---
quick_id: 261207-om2
status: complete
date: 2026-12-07
---

# Remove the hard Hero-header background plate

## Implementation

- `GameHeader` now detects an active Hero content URL and applies a dedicated
  modifier only in that state.
- The Hero modifier replaces the broad opaque header gradient with a local,
  token-based transparent radial contrast gradient. Existing title shadows and
  action controls retain readable local contrast while the Hero and selected
  page background remain visible around the header.
- Headers without an active Hero retain their existing desktop and mobile
  backdrop. Media selection, provider behavior, upload behavior, and placements
  were not changed.
- The frontend architecture documentation distinguishes the Hero media alpha
  mask from the header's local Hero-active contrast treatment.

## Verification

- `npm run typecheck` in `frontend` passed.
- `npm run build` in `frontend` passed. Existing CSS pseudo-class,
  third-party `eval`, and bundle-size warnings remained unchanged.
- No testsuite, browser automation, Docker resource, or provider request ran.

## Root UAT handoff

**Root UAT remains open and is not claimed as passed.** Root checks
`http://127.0.0.1:3100` at desktop and mobile widths: an active Hero has no
hard black header rectangle, title/logo/actions remain legible, and a game
without an active Hero retains the prior header backdrop. Regression, merge,
push, and release were not run.

## Self-Check: PASSED

The modified header, architecture documentation, quick plan, summary, and
state entry exist. The implementation commit recorded below contains no file
deletions.
