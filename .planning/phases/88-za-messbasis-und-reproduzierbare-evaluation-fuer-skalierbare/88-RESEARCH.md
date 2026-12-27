# Phase 88: ZA Messbasis und reproduzierbare Evaluation fuer skalierbare Spielerkennung - Research

**Researched:** 2026-12-27
**Domain:** Deterministic metadata-learning evaluation and synthetic scale observation
**Confidence:** HIGH for the static in-process baseline, MEDIUM for operational budgets because no real large corpus is in scope

## Current-state findings

- `backend/tools/phase72_learning_measurement.py` is a safe in-process baseline:
  it generates 100,000 synthetic records, imports only pure learning modules,
  requires an output directory below `TMPDIR`, and makes no configured service,
  provider, database, cache or media call.
- It currently measures one fixed population and three decision examples. It
  does not version a labelled evaluation dataset, isolate game-family splits,
  calculate quality metrics, or describe a 500,000-entry workload.
- `ScanDecisionResolver` explicitly labels exact, suggestion and open outcomes
  and keeps its rank score separate from a probability. The current resolver
  reads model, exact link, candidate and community snapshot state before its
  cache lookup. Phase 88 must observe that arrangement without mutating it.
- `docs/analysis/crawler-metadata-misassignment-analysis-2026-12-09.md`
  establishes that the historical Dev inventory lacks independently confirmed
  error labels and cannot justify a quality-rate claim.

## Architecture decision

Use a dedicated, standard-library development runner in `backend/tools/` and a
small reviewed fixture manifest. It must never import configured application
entrypoints, open a connection, access filesystem game paths or issue a
provider request. The runner shall validate label status, split by identity and
family, evaluate only confirmed/corrected held-out labels, identify exact
catalog matches separately from transfer, and write a deterministic JSON
observation under `TMPDIR`.

Keep a distinct in-memory scale probe for 100,000 and 500,000 entries. Its
numbers are synthetic operation/RSS observations with workload metadata, not
database, provider, UI or production latency claims. A later phase can replace
it with isolated-service measurements only under the same reported conditions.

## Plan topology

| Plan | Wave | Depends on | Outcome |
|---|---:|---|---|
| 88-01 | 1 | none | Versioned safe fixture contract and deterministic evaluator with identity-safe splits and quality/transfer metrics. |
| 88-02 | 2 | 88-01 | Bounded 100k/500k synthetic scale probe, report schema, and documented baseline budgets. |
| 88-03 | 3 | 88-01, 88-02 | Architecture documentation, reproducible invocation, static compilation/lint and output inspection. |

## Constraints

- Do not add or run tests before Root UAT. Use only static compilation, lint,
  type/build where relevant, and direct execution of the new developer runner.
- Do not run browser automation, persistent stacks, NAS access, external
  metadata lookups, destructive operations or deployment.
- Do not represent fixture proposals or automatic results as human ground truth.
- Keep runtime modules below 500 logical lines and document all data/metric
  limits alongside the runner.
