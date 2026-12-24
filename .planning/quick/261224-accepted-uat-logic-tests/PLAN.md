---
quick_id: 261224-accepted-uat-logic-tests
title: Add direct regressions after accepted media and manual-match UAT
status: in_progress
created: 2026-12-24
scope: accepted-uat-logic-tests
depends_on:
  - 261224-manual-match-provider-variants
---

# Direct regressions after accepted UAT

## Confirmed context

Root has approved the Live UAT for job 261223-d4e0. The approved behavior
includes deferred automatic media selection, stable gallery filling, protected
manual role choices, provider-specific manual confirmation, and bounded manual
search variants. This task may now add direct tests, but must not replay the
browser flow, access external providers, mutate Dev data, or run a full suite.

## Steps

1. Add pure owned-media selection contracts for pending roles, deferred
   publication, role-correct max-five gallery filling, stable repetitions, and
   independent manual intent protection.
2. Add direct bounded provider-variant contracts for per-provider fallback,
   native-ID deduplication, rejected edition/remake alternatives, and isolated
   provider failures.
3. Extend the direct manual-match finalization contracts to prove automatic
   selection runs only after successful first identification and receives the
   persisted ROM ID.
4. Run only these new or directly affected test files, then focused formatting
   checks, record the exact evidence, inspect the diff, and commit. Product
   files change only if a test exposes an actual defect.

## Acceptance criteria

- Tests call handler functions and endpoint-effect functions directly, with no
  mouse, click, snapshot, browser, provider, NAS, or database-Dev interaction.
- Gallery assertions distinguish screenshots from mixed backgrounds, retain at
  most five unique placements, and keep manual choices untouched.
- Variant assertions prove failed providers do not hide usable results and
  unsafe DX/Remake alternatives are not silently selected.
- The focused tests and checks are green before commit.
