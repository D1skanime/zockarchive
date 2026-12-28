---
quick_id: 261228-omd-qualit-ts-gate-reparieren-fixture-entrop
job_id: 261228-89e0
status: complete
completed: 2026-12-28
subsystem: metadata-learning
tags: [phase90, fixture, calibration, scan-decision, security]
commits: [7e3b4cf33]
---

# Quality-gate repair summary

Phase 90's synthetic fixture now uses short, deterministic opaque labels, and
the two runtime modules are split by calibration and provider-target
normalization responsibilities.

## Accomplishments

- Replaced hash-shaped fixture stand-ins and token values that Checkov detected
  with deterministic, safe fixture labels while retaining repeated-identity
  relationships.
- Moved report-only calibration calculations into `phase90_calibration.py`.
- Moved legacy-compatible exact-link lookup and provider-qualified Community
  target normalization into `scan_decision_targets.py`.
- Reduced `phase90_evaluator.py` to 332 lines and `scan_decision.py` to 398
  lines without changing their public entry points.

## Verification

- `trunk check --scope security --no-fix` for the five affected files: passed,
  no issues.
- `uv run python -m compileall` for the four runtime modules: passed.
- `git diff --check`: passed.
- No tests were added, changed, or run, per the pre-UAT constraint.

## Task Commit

- `7e3b4cf33` `fix(phase90): Qualitätsgate-Befunde beheben`

## Documentation

No external architecture boundary changed. The new modules retain internal
learning responsibilities already documented for the evaluator and resolver.

## Deviations from Plan

None. The initial safe digest labels still triggered Checkov because the
remaining fixture lifecycle-token values were long enough to be classified as
high entropy. They were shortened consistently as part of Task 1, preserving
their opaque-token semantics and equality relationships.
