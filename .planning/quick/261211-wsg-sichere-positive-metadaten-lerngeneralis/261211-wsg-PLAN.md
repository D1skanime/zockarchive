---
quick_id: 261211-wsg
title: Secure positive metadata-learning generalization against unrelated and edition matches
status: complete
created: 2026-12-11
---

# Conservative positive-learning guard repair

## Goal

Keep the already demonstrated positive-only spelling generalization, while
making an automatic metadata scan fail open for unrelated filenames and
explicit base-game contexts. Preserve all existing manual labels and the
retained isolated UAT state.

## Tasks

1. Remove archive, format, and standalone ordinal tokens from bounded learning
   candidate lookup. Require a proposed target to have a meaningful overlap
   with at least one retained original confirmation context, while keeping a
   genuinely conflicting target available as a comparison candidate.
2. Treat an explicit base-game marker in the unchanged original source context
   as incompatible with a target that does not explicitly describe a base
   game. Preserve sequel, serial, platform, edition, region, and language
   guards, then rebuild only derived state through a learner-version change.
3. Apply the same evidence explanation to manual search presentation, map the
   active positive-evidence reason codes to localized UI text, document the
   new fail-open contract, and verify with read-only local model probes plus
   type/lint/build checks. Do not write labels, reset the UAT stack, or run a
   test suite.

## Acceptance criteria

- A filename sharing only format tokens or an ordinal receives no learned
  candidate and remains open.
- An explicit base-game source remains open instead of being assigned to a
  differently described expansion target.
- A true held-out word/spelling variant with multiple meaningful original
  context anchors can still become a conservative suggestion, and its reason
  is visible in the manual-match UI.
