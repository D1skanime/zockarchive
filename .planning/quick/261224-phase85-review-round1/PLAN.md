---
title: Repair Phase 85 independent review blockers
type: quick
status: in_progress
---

# Phase 85 review-round-one repair

## Scope

Repair the three confirmed Phase 85 regressions without weakening tests or
changing the safety boundary of the metadata scan and community catalog. Keep
direct archive ROM eligibility exactly as it was before the Game Boy folder
candidate extension, consume compatible confirmed provider links without
turning them into cross-provider identity assertions, and make a later global
community withdrawal survive activation and rollback of older generations.

No tests are added or run before live acceptance. This quick task does not use
browser automation or manual browser inspection, external providers, databases,
Docker, Portainer, NAS, deployment, merge, push, or release resources.

## Steps

1. Correct `backend/handler/metadata/ss_main_file_candidates.py` so the new
   GB/GBC/GBA folder-member path requires its explicit cartridge extension,
   while the pre-existing `is_direct_game_file` path remains governed by the
   platform's established top-level policy. A direct top-level archive such as
   `.zip` or `.7z` must therefore continue to reach ScreenScraper when it did
   before this folder fix. Retain the bounded ordering, checksum preference,
   path containment checks, and rejection of recursive folder descendants.

2. Replace the single-link ambiguity behavior at the learning decision
   boundary with a provider-qualified exact lookup. Update
   `backend/handler/metadata/learning/repository.py`,
   `backend/handler/metadata/learning/scan_decision.py`, and only their direct
   consumers as needed, so one source context may expose each active compatible
   `(provider, provider_id)` link deterministically. The scan pipeline must be
   able to obtain `EXACT` independently for IGDB, ScreenScraper, and LaunchBox
   from the same confirmed context, without using ranking's independent-context
   threshold and without treating those distinct provider targets as one
   provider's result. Preserve fail-open behavior for stale state, missing
   targets, conflicting targets within the same provider, and provider-result
   validation.

3. Strengthen catalog generation activation in
   `backend/handler/database/metadata_catalog_handler.py` and the existing
   community-evidence projection/retraction helpers. When a later active or
   retired generation records a valid tombstone for evidence from an older
   generation in the same dataset namespace, selecting or rolling back to that
   older generation must retain the withdrawal in the effective projection.
   Keep activation and rollback limited to complete verified projections and
   preserve local personal-evidence precedence. Do not mutate package history,
   invent a global delete, or allow a malformed withdrawal to suppress data.
   Advance the projection cache token whenever the effective tombstone set
   changes so a cached suggestion cannot survive the withdrawal.

4. Inspect affected imports, call paths, and concise domain documentation for
   the changed contracts. Run only permitted focused static checks (Python
   compilation, scoped Trunk, and `git diff --check`), update the Quick Task
   entry in `STATE.md`, write `SUMMARY.md`, and commit the complete repair with
   a concise German subject. Do not create, weaken, or execute tests.

## Acceptance criteria

- A direct top-level GB/GBC/GBA archive candidate preserves legacy
  ScreenScraper eligibility, while only direct folder cartridge members are
  extension-restricted and recursive descendants stay excluded.
- Multiple active, compatible provider confirmations for one context can each
  be reapplied as their own provider-qualified exact decision; no ranker
  evidence-count fallback is required for that known context.
- A valid later community tombstone remains effective after activating or
  rolling back to the older generation containing its original evidence, and
  malformed tombstones remain fail-closed.
- No tests or prohibited runtime resources are used; focused static checks and
  diff inspection pass before the German commit.
