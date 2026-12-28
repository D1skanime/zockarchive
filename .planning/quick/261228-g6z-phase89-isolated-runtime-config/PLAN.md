---
quick_id: 261228-g6z
status: planned
phase: 89-za-lernpfad-stabilisieren-und-skalieren
scope: isolated-smoke-runtime-configuration
files_expected:
  - backend/tools/phase89_isolated_profile_runtime.py
  - backend/tools/phase89_isolated_profile_harness.py
  - backend/tools/phase89_profile_setup.py
  - docs/analysis/learning-service-profile.md
  - docs/analysis/learning-phase89-uat-handoff.md
  - .planning/quick/261228-g6z-phase89-isolated-runtime-config/SUMMARY.md
---

# Quick task: run the isolated Phase 89 smoke with explicit runtime configuration

## Objective

Make the exact `--scale smoke` harness pass its migration, seed and profiler
steps in the disposable internal network. The baseline and branch rows must
only become measured after the profiler observes a hit and miss, and cleanup
must be reported only after the owned resources are absent.

## Task 1: Build a fail-closed runner environment for each nonce-owned source row

Modify `backend/tools/phase89_isolated_profile_runtime.py` and
`backend/tools/phase89_profile_setup.py`.

- Generate an ephemeral application secret in memory for each source row and
  pass it only to the runner process. Pass the checked nonce-bound `DB_*`,
  `ROMM_DB_DRIVER`, `REDIS_*`, seed DSN/database, `TMPDIR`, and the private
  Phase 89 password variables to migration and seed commands. The migration
  configuration must address the same internal MariaDB schema that the seed
  and profiler read.
- Preserve the profiler boundary: reject inherited active-service variables
  before provisioning and expose only the approved `PHASE89_*` credential
  variables plus the checked harness configuration when the profiler starts.
  Do not add localhost defaults, host ports, host/NAS/Dev mounts, provider
  access, or an environment-file fallback.
- Create the Docker network with `--internal`; use no published ports. Mount
  only the evidence directory and the exact source checkouts read-only.
  Select the migration command per source checkout or validate schema
  equality before sharing it, never assume the branch migration applies to
  main.
- Retain a short, redacted stderr excerpt and the first failed stage in the
  manifest for migration, seed and profiler failures. Never serialize secret
  values, DSNs, full environments, SQL credentials or raw container output.
  Remove each owned container with anonymous volumes, then verify only the
  nonce-named containers, volumes and network are absent before recording
  `confirmed_absent`.

## Task 2: Execute and report the exact smoke admission run

Modify `backend/tools/phase89_isolated_profile_harness.py` and the two Phase
89 operational documents.

- Keep `smoke` as the sole admissible scale. Run it in the foreground on the
  exact supplied read-only main checkout (`44262e34b8caf1276f7f41c1001469d564c5172a`)
  and branch checkout, each with a fresh nonce-owned MariaDB, Valkey, schema,
  cache namespace and generated application secret.
- Distinguish `PROVISIONED`, `SEEDED`, `MEASURED`, `OPEN` and cleanup state in
  the manifest. A source row is `MEASURED` only if its profiler report records
  an observed hit and miss; migration/seed completion alone is not a result.
  Cleanup failure or unavailable storage evidence remains `OPEN`.
- Execute exactly `--scale smoke` after implementation. Record source
  revisions, scale, observed decisions, first redacted failure if any, and
  end cleanup disposition. Update the documents with only observed results;
  state that 100k/500k, HTTP/API and scan-job parallelism remain out of scope
  for this run.
- Create the quick `SUMMARY.md`, update the quick-task state according to the
  existing workflow, run scoped formatting/lint/compile and `git diff --check`,
  then commit the code and documentation on `ki/za-261227-cf91`. Do not add or
  run tests, execute a suite, merge, release, push, call providers, scan NAS,
  or use global Docker cleanup.

## Verification

- `--scale smoke` reaches both exact source revisions with isolated services;
  each successful row includes profiler-observed hit and miss and a confirmed
  cleanup result.
- The internal network has no published ports, no inherited service
  configuration is accepted, and all diagnostic output is redacted.
- Scoped `trunk fmt` and `trunk check`, `python -m compileall` for changed
  tools, `git diff --check`, and the active 450-line limit pass. No tests are
  run.

## Browser disposition

No browser check applies. This quick task changes backend-only disposable
profiling tools; project rules prohibit creating a browser or UAT harness for
them, and there is no desktop or mobile surface to click through.
