# Phase 92 Community Management UI contract

Status: design reference captured, implementation pending.

The approved reference is `/home/d1sk/ki-run/tasks/za-intelligence-community-sketches/za-community-management.html`.
Use its overview, catalog, translation coverage, contributions, conflicts,
learning evidence and packages navigation. Desktop supports a compact list and a
split review layout; mobile keeps filters, actions and details reachable without
horizontal page overflow. Adapt existing v2 `ZA*` primitives and semantic tokens,
with native keyboard order, accessible labels and responsive breakpoint handling.
Do not introduce example metrics as real data.

The catalog uses server filters and bounded pagination. A selected translation
matrix cell opens the corresponding platform and exact-locale missing-text list.
Contributions show source, review state and revision; conflict views explicitly
distinguish known impact from unknown reach. Selection uses a server-side reference
and the preview precedes confirmation. Evidence and package views retain the
separate local/community and publisher/recipient authority boundaries.

Handle loading, empty, forbidden, stale generation, partial data and failure states
explicitly. Keep filters and current tab reproducible in the URL, and invalidate
previews when their underlying selection or revisions change. Localizations cover
all configured locales. Do not provide button affordances for unavailable actions
as if they were implemented. New stories and tests are deferred until the human's
explicit post-UAT instruction. The human performs desktop/mobile browser review.
