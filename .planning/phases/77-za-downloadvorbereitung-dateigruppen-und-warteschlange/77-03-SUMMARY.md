# Plan 77-03 Summary

## Delivered

- Added a persisted-detail response projection with all eight download
  categories, per-member IDs, names, sizes, classifications, preparation
  state, default selection and structure-bound main-game guidance.
- Hydrated source-version relationships with ROM details, then derive member
  readiness from the current scanner binding only. The projection does not
  inspect or hash library files.
- Kept selected-member validation in immutable manifest creation and removed
  the legacy manifest-POST inventory preparation path. A click now references
  ready source versions or rejects unavailable evidence; transfer preflight
  remains intact.
- The existing owner-scoped manifest and order interface remains the queue
  authority. It receives the selected member IDs and is idempotent for the
  same owner and manifest. Cross-manifest `(owner, ROM, member)` merging would
  require a new persistent order-member mapping and migration, so it is
  deliberately not introduced as a second queue model in this plan. Wave 6
  consumes the selected-member contract through the existing queue authority.

## Verification

- `PYTHONPYCACHEPREFIX=<temporary> uv run python -m compileall -q` for the
  changed response, endpoint, handler and model modules: passed.
- `trunk check` for the six changed backend files: passed after formatting
  autofixes.
- `git diff --check`: passed.
- No tests, browser automation, Docker, or external services were used.
