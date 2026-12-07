---
quick_id: 261207-row
status: complete
date: 2026-12-07
---

# Restore compact Game Details headers without an active Hero

## Implementation

- `GameHeroHead` now applies `r-v2-det__game-head--with-hero` only when the
  ROM has both an active owned Hero identifier and an active Hero content URL,
  using the same predicate as `GameHeader`.
- The Hero reservation and bottom alignment in `gameDetails.css` are scoped to
  that modifier for desktop and mobile. No-Hero headers therefore return to
  their content-driven height, while accepted Hero geometry remains unchanged.
- No media, provider, placement, or test behavior changed.

## Verification

- `npm run typecheck` in `frontend` passed.
- `npm run build` in `frontend` passed. Existing CSS pseudo-class,
  third-party `eval`, and bundle-size warnings remained unchanged.
- `git diff --check` passed.
- No testsuite, browser automation, Docker resource, or provider request ran.

## Root UAT handoff

Browser verification is intentionally delegated to Root on port 3100. Root
checks one active-Hero ROM and one ROM without an active Hero on desktop and
mobile. The former keeps its Hero geometry; the latter has no Hero-sized blank
space above the content header. This remote agent does not claim browser UAT.

## Deviations from Plan

None - plan executed exactly as written.

## Self-Check: PASSED

The focused implementation files, Quick plan, summary, and state entry exist.
