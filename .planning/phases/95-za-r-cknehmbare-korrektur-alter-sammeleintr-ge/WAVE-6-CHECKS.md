# Wave 6: detail loading, play history and netplay

- Tested runtime commit: `43af8dc22`. Commands used
  `ROMM_BASE_PATH="$TMPDIR/probe-base" ROMM_AUTH_SECRET_KEY=<synthetic> PYTHONPATH=backend PYTHONPYCACHEPREFIX="$TMPDIR/pycache" .venv/bin/python "$TMPDIR/<script>"`.
  Scripts and the SQLite database are temporary; the secret is invented.
- `wave6_history_probe.py`: passed. It reuses `wave2_fullprobe.py`, which
  invokes actual full/simple detail and physical readers on unconstrained
  synthetic SQLite tables. Normal detail 12 is present, restricted public
  detail 12 absent, physical detail 12 present. Full and simple paths agree.
  FakeRedis and substituted SQLite search are inherited from Wave 2; schema,
  middleware and supported dialects are not demonstrated.
- Actual `get_sessions`, `get_total_play_time`, and wrapped public history
  endpoint were invoked with an injected SQL predicate and shared synthetic
  session adapter. ROMs 11 and 12 carry 7,000 and 13,000 ms; null and missing
  owner 999 carry zero. Public session ROMs are `[0,11,12,999]` normally and
  `[0,11,999]` restricted (0 denotes null), totaling 20,000 and 7,000 ms.
  Physical sessions retain all four. Endpoint matches public results. The
  internal per-ROM total remains 7,000/13,000 under both policies and has no
  current caller in the backend; it is not a public aggregate. Future callers
  must enforce visibility. User authentication middleware was substituted;
  invalid foreign-key owner 999 is possible only in this unconstrained schema.
  Quick `270101-2m4` is inherited only within its recorded scope. The first
  two probe attempts failed from a wrong import and synthetic column affinity;
  after correcting the temporary script the run passed.
- `wave6_netplay_probe.py`: passed using actual list, open, join and Redis
  handler with FakeRedis and a substituted socket server. Normal list 11
  returned rooms `r11` and `forged`, list 12 returned `r12`. With injected
  restriction 12, list 12 returned empty, join 12 and new open 12 returned
  `Room not found`; 11 remained available. Default, malformed, stale 999 and
  forged 11 rooms were joinable. All six rooms remained stored. The probe
  substitutes the catalog database lookup, authentication and socket transport.
  It does not establish the bundled emulator's socket payload or identity.
- `netplay:rooms` is a Redis hash. Client-supplied game IDs are not trusted
  bindings: a forged visible ID can stand for another game, and missing,
  malformed, stale and nonpositive IDs have no proven identity. Activation
  requires trusted binding, a policy for existing rooms and coordination of
  in-flight events. This is an open activation blocker, not covered protection.
  No rooms were disconnected or deleted. Cache transition race and other open
  cases from Waves 2-5 remain open.
- Both `require_catalog_suppression_coverage` and
  `require_catalog_correction_fence_coverage` raised in the probe. No guard or
  production policy changed. `compileall` for all five plan files passed,
  `trunk check` on the three modified Python files passed, the commit hook
  checked all four modified files, and `git diff --check` passed.
- No actual user data, NAS, live services, external requests, browser,
  permanent tests, full suite or deployment were used. Earlier Phase 94
  evidence and previous waves retain their stated substitutions and limits.

## Bausteine und Storybook

nichts Sichtbares: Backend-only. The orchestrator runs the wave counter.

- Storybook wave counter: `ki-storybook-check za --base main --job 270101-ac35 --wave 6` passed; no visible components.
