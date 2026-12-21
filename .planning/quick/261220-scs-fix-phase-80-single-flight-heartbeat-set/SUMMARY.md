---
quick_id: 261220-scs
title: Fix Phase 80 single-flight heartbeat settlement guard
status: complete
completed: 2026-12-20
commits:
  - 7a55ec0ef
---

# Phase 80 single-flight heartbeat settlement guard fixed

Online evidence now supersedes a heartbeat probe's state authority without
dropping the still-pending probe reference. Subsequent suspect evidence joins
that same heartbeat until its matching settlement handler releases ownership,
while the generation guard continues to prevent stale results from committing.

## Changed

- Removed the premature `currentProbe` clearing from
  `supersedeWithOnlineEvidence()`.
- Kept the single clearing assignment in the matching probe-settlement
  `finally` handler.
- Preserved authentication, setup, stale-chunk recovery, manual retry,
  scheduling, hysteresis, and the no-reload recovery behavior.

## Verification

- `cd frontend && npm run typecheck` passed.
- The planned `trunk check --filter frontend/src/v2/composables/useServerConnection/index.ts`
  was rejected because this Trunk version interprets `--filter` as a linter
  name. The equivalent focused command
  `trunk check frontend/src/v2/composables/useServerConnection/index.ts`
  checked one file and passed.
- `cd frontend && npm run build` passed. It retained existing CSS `:deep`,
  third-party `eval`, and large-chunk warnings.
- No tests, browser actions, browser UAT, deployment, infrastructure, NAS, or
  provider actions were run before Root Live UAT.

## Commit

- `7a55ec0ef` `fix(phase-80): Single-Flight-Heartbeat bis Settlement halten`

## Deviations from Plan

None. The focused Trunk command used the installed CLI's supported positional
path syntax after its planned filter form was rejected; it checked the same
single source file.

## Known Stubs

None. The modified coordinator has no user-visible placeholder or empty data
path.

## Next Step

The static Phase 80 blocker is closed. Root still owns the prepared desktop and
mobile Live UAT in `80-UAT.md`.

## Self-Check: PASSED

- Found `frontend/src/v2/composables/useServerConnection/index.ts`.
- Found code commit `7a55ec0ef` in Git history.
