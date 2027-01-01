# Wave 3: collection and statistics readers

- Tested runtime commit: `f2df2d3a7`. The implementation refreshes a previously
  loaded collection only when the public predicate is restricted. Normal
  production policy remains unrestricted, and both protection guards remain
  unconditionally closed.
- Command: `ROMM_BASE_PATH="$TMPDIR/probe-base" ROMM_AUTH_SECRET_KEY=<synthetic> PYTHONPATH=backend .venv/bin/python "$TMPDIR/wave3_probe.py"`.
  Exit 0. The script and disposable SQLite database exist only under job TMPDIR.
  Tables were derived from model column names without migrations or constraints;
  integer and boolean columns have SQLite integer affinity. Only invented values
  were inserted. Predicate injection is confined to the probe.
- Actual handler calls returned normal collection members `[11,12]`, restricted
  `[11]`; an empty collection stayed empty. Virtual membership returned the same
  members, an empty virtual group returned `[]`, and an orphan owner returned
  `[99]` under either policy. Count and total size were 2/30 normal and 1/10
  restricted. The actual physical scalar reader returned `[11,12]` in both.
- Endpoint bodies were called through their wrapped functions with a synthetic
  request and handler adapter sharing the isolated session. Normal and restricted
  responses matched the handler; the owner's empty collection remained present,
  another user's private collection was excluded from list and its detail raised
  `HTTPException`. Authorization middleware and role-based hidden ROM handling
  were not exercised. Endpoint catalog lookup was substituted by an in-memory
  predicate, not an actual database visibility lookup.
- Before the fix, retaining a collection object in the same SQLAlchemy session
  across a policy change returned `[11,12]` under restriction. After the fix the
  same probe returned `[11]`. This is an intentionally injected future policy,
  not evidence that production suppression is enabled.
- `PYTHONPYCACHEPREFIX="$TMPDIR/pycache" .venv/bin/python -m compileall -q backend/handler/database/collections_handler.py backend/handler/database/stats_handler.py backend/endpoints/collections.py`: passed. `trunk check backend/handler/database/collections_handler.py`: passed after formatter adjustment. Commit hook checked all three changed files successfully; `git diff --check` passed.
- Open: supported database dialects, migrated schema, authorization middleware,
  caller-specific hidden memberships, other statistics and virtual view/cover
  readers are not demonstrated by this probe. Phase 94 evidence retains its
  original scope; later waves and packages must not infer wider coverage. No
  cache behavior was newly asserted here; Wave 2's invalidation race remains
  open. No production data, NAS, live service, browser, full suite, permanent
  test, deployment, or release was used.

## Bausteine und Storybook

nichts Sichtbares: Backend-only. The orchestrator runs the required wave counter.

- Storybook wave counter: `ki-storybook-check za --base main --job 270101-ac35 --wave 3` passed; no visible components.
