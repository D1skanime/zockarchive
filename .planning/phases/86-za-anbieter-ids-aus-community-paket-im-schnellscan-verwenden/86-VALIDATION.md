# Phase 86 Validation Contract

## Pre-UAT static-only exception

`workflow.nyquist_validation` is enabled, but the job-level pre-UAT rule is
authoritative for this phase. Before live acceptance, Phase 86 must not create
or run tests, guard tests, browser checks, UAT harnesses, provider requests,
or database/runtime fixtures. This document is the Nyquist exception record,
not evidence that the deferred behavior has been exercised.

## Permitted technical evidence

After every implementation plan is complete, Plan 86-04 runs only these
targeted static checks:

- `trunk check` across every backend Python file changed by Plans 86-01 to
  86-03, including the repository's configured lint and type checks.
- `uv run python -m compileall` across that identical backend-file set with
  `PYTHONPYCACHEPREFIX` under `$TMPDIR`.
- `trunk check` for the two affected English architecture documents and
  `git diff --check`.

The executor records command status and redacted diagnostics only. It does not
record environment values, private package contents, NAS paths, provider URLs,
credentials, or live-provider results.

## Deferred validation after authorization

Root's later isolated UAT verifies the supplied package through normal staging
and activation against the 52 read-only folders, an empty isolated database,
separate media path, and isolated cache. It records decision origin, selected
provider target, actual provider calls, saved-media result, open reason, and
provider failure per title, while retaining the data logger as unassigned and
reporting ScreenScraper 403 separately. A small identical no-Community sample
provides the comparison. Tests are deferred until explicit post-acceptance
authorization.
