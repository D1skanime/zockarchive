---
quick_id: 261228-k9m
status: planned
phase: 89-za-lernpfad-stabilisieren-und-skalieren
scope: smoke-case-contract-and-100k-preflight
files_expected:
  - backend/tools/phase89_profile_keys.py
  - backend/tools/phase89_profile_seed.py
  - backend/tools/phase89_learning_service_profile.py
  - backend/tools/phase89_isolated_profile_harness.py
  - docs/analysis/learning-service-profile.md
  - docs/analysis/learning-phase89-uat-handoff.md
  - .planning/quick/261228-k9m-phase89-smoke-case-preflight/SUMMARY.md
---

# Quick task: correct isolated smoke cases and prepare the 100k admission

## Objective

Make the four smoke cases explicit, so a revoked event has no exact projection,
the candidate case reaches the candidate projection without an exact-link short
circuit, the exact case remains exact, and the miss remains a miss. Add a
read-only 100k preflight that measures local free storage and applies a
conservative budget from the measured smoke schema, without starting a 100k
seed or workload.

## Task 1: Materialize and observe the four source cases

- Seed inactive original evidence plus a retraction for the revoked case.
- Seed candidate evidence under distinct, overlapping source contexts, not the
  candidate input context. Its resolver read must therefore have no exact link.
- Record per-case expected and observed level, target, exact-link count and
  candidate count from the actual isolated database on both source revisions.
- Make the smoke row OPEN if a case fails its declared contract. Do not change
  product resolver behavior or add tests.

## Task 2: Provide an honest 100k start preflight

- Reuse only a measured smoke manifest and the versioned scale fixture to
  calculate a conservative space budget. Record measured free Docker storage,
  smoke storage, growth factor, required bytes and readiness separately from
  any workload status.
- `--scale 100k` performs this preflight only. It must not create services,
  migrate, seed, access providers, or claim a measurement. Insufficient space
  stays OPEN with a reproducible reason.
- Run the isolated smoke on immutable main and the committed branch, then run
  only the 100k preflight. Update operational documentation, quick summary and
  state, run scoped formatting/lint/compile and whitespace validation, then
  commit.

## Browser disposition

No browser check applies: the changed files are backend-only disposable
profiling tools, and repository policy prohibits a browser/UAT harness here.
