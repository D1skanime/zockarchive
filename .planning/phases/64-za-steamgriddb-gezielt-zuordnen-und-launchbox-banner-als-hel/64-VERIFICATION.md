---
status: human_needed
---

# Phase 64 verification

## Technical evidence

- `cd frontend && npm run typecheck` passed.
- `cd frontend && npm run build` passed. Existing CSS `:deep` and bundled PDF
  dependency warnings remain unrelated pre-existing build warnings.
- Scoped `trunk check` for all changed source and documentation files passed.
- No tests were added or run, as required before live UAT.
- No browser automation, database mutation, library scan, or live metadata
  provider request occurred.

## Demon's Souls diagnostic boundary

No current reproducible local catalog failure was available without changing
user data or contacting a provider. The prior observed state already had IGDB,
ScreenScraper, and LaunchBox associations and later displayed IGDB artwork. No
title-specific workaround or mutation was introduced.

## Human verification

### New or changed

1. Open an existing PS3 ROM's **Match ROM** dialog. Verify SteamGridDB appears
   as a named source filter and is disabled when its provider is unavailable.
2. Search a deliberately distinctive title with SteamGridDB enabled. Verify
   SteamGridDB candidates appear even if other providers return no candidate;
   select one intentionally and verify the existing metadata IDs, name, cover,
   and selected media stay unchanged while only the SteamGridDB ID changes.
3. For a game with a real stored LaunchBox `Banner`, run the existing explicit
   media refresh twice. Verify it is offered under Heroes, does not become
   active automatically, remains provider-labelled, and creates no duplicate.

### Only changed internally, must look as before

1. Desktop and mobile Match ROM dialog layout, all non-SteamGridDB filters, and
   grid/list switching should retain their previous appearance and behavior.
2. Existing Hero/banner layout, its 1.8 second transition, animated SteamGridDB
   Heroes, uploaded Heroes, selected cover, artwork, background, and logo must
   retain their previous behavior.

## Deferred

Post-acceptance targeted tests and Storybook coverage require a later explicit
ki-run instruction. No live-provider evidence is claimed for a LaunchBox Banner
absent from a particular catalog entry.
