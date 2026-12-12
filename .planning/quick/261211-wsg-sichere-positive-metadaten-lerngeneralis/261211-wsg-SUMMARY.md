---
quick_id: 261211-wsg
title: Secure positive metadata-learning generalization against unrelated and edition matches
status: complete
completed: 2026-12-11
---

# Conservative positive-learning guard repair summary

## Delivered

- Learning-candidate indexing now excludes archive syntax, generic packaging
  terms, and standalone ordinal tokens. A ranked provider target must also
  share at least two identity-bearing anchors with a retained original manual
  confirmation context before it can be suggested.
- An explicit base-game source marker is incompatible with a target that does
  not explicitly identify itself as a base game. Existing sequel, serial,
  platform, region, language, and edition guards remain unchanged.
- Learned suggestions are now presentation-only. Automatic scans keep the
  original filename for normal provider lookup, so resolving a preselected
  target title cannot turn a tentative learning result into an automatic
  assignment. Exact confirmed context links still use their provider ID.
- Manual search evaluates evidence per provider target, exposes localized
  independent-context, positive-profile, and insufficient-context reasons,
  and de-duplicates repeated explanation chips.
- Incrementing the local learner version rebuilds only its derived projection
  from retained active events on the next read. It does not add, remove, or
  alter a UAT label.

## Verification

- A read-only local probe confirmed a held-out spelling variant retains its
  meaningful anchors, an unrelated archive name has no indexed overlap, an
  explicit base-game source conflicts with the expansion target, and a
  suggestion cannot supply a scan lookup title.
- Backend compilation, scoped Trunk check, locale parity/sort checks,
  frontend typecheck, and frontend production build passed. No test suite and
  no new test were run.
- The retained isolated app was restarted with its existing persistence and
  responds with HTTP 200. Fresh desktop and mobile login screenshots were
  inspected. No login credentials were available to the agent, so no UI
  confirmation, scan, or label was performed or changed.

## UAT handoff

Use fresh Root-provided filenames for the next Quickscan because old unmatched
ROMs can be skipped. Confirm the unrelated and explicit base-game guards stay
open, then open manual matching for a fresh true spelling variant and confirm
the localized evidence chips. The stack, account, DB, Valkey, labels, fixtures,
and keep declaration remain preserved.
