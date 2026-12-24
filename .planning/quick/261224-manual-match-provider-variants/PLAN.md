---
title: Bounded provider variants for manual console matching
type: quick
status: in_progress
---

# Bounded provider variants for manual console matching

## Confirmed context

ROM7097 already has the explicitly confirmed Game Boy IDs IGDB1028, SS2967,
LaunchBox3193, and SGDB34336. This repair must not mutate that ROM, its cover,
source filename, learning evidence, NAS files, or persistent Dev data.

## Scope

The existing `/search/roms` path performs the normal provider search once.
Only providers with no usable result receive a bounded, sequential fallback
query derived from the submitted title. Variants retain numbers, edition and
platform terms; they cover article ordering, punctuation and a characteristic
post-colon/post-dash title. Provider-native IDs remain separate and are merged
only by provider plus ID. Fallback candidates remain explicit operator choices.

## Steps

1. Add a focused backend helper that derives a small stable variant list and
   performs at most one successful fallback lookup per missing provider while
   preserving provider failures independently from empty results.
2. Use it in the existing console manual-match endpoint, preserving platform
   arguments and the current merged-result/learning path. Return bounded
   provider-failure names as a response header so partial results survive.
3. Surface a warning in the existing dialog when only individual providers
   failed, without treating that state as no results. Update architecture
   documentation and add a Storybook state for the visible warning.
4. Run targeted static checks only, record the quick summary and state, inspect
   the intended diff, and commit. No tests, browser, live provider, database,
   NAS, Docker, or deployment action is permitted before Root UAT.

## Acceptance criteria

- A single full Zelda query can supply a missing ScreenScraper short-title
  result without querying every variant/provider combination.
- Native IDs deduplicate per provider and no fallback strips sequel, edition,
  platform, or remake qualifiers.
- Partial provider failure remains visible while usable results remain selectable.
- Existing confirmed associations and learning inputs remain untouched.
