---
quick_id: 261228-omd-qualit-ts-gate-reparieren-fixture-entrop
job_id: 261228-89e0
title: Repair Phase 90 fixture entropy and runtime file-size gate failures
status: planned
created: 2026-12-28
scope: phase90-quality-gate-repair
---

# Repair Phase 90 quality-gate failures

## Objective

Resolve the 13 Checkov high-entropy findings in the synthetic Phase 90 fixture
and restore the 450-logical-line limit for the two newly added runtime modules,
without changing the resolver, evidence, fallback, or evaluation behavior.

## Read first

- `AGENTS.md`
- `CLAUDE.md` (backend-development and code-size rules)
- `.planning/STATE.md`
- `backend/tools/phase90_learning_evaluation_fixture.json`
- `backend/handler/metadata/learning/phase90_evaluator.py`
- `backend/handler/metadata/learning/scan_decision.py`
- `backend/handler/metadata/learning/phase90_arm_evaluation.py`
- `backend/handler/metadata/learning/phase90_contracts.py`

## Constraints

- Do not add, change, weaken, skip, or run tests. Do not add lint suppressions.
- Keep the fixture synthetic, deterministic, and safe to commit. It must not
  contain hash-shaped or high-entropy stand-ins that can be mistaken for a
  secret.
- Preserve every existing public import and `ScanDecisionResolver` contract.
  The active scan continues to make exact, suggestion, and OPEN decisions with
  the same provenance, provider qualification, cache, candidate-cap, and
  conflict behavior.
- Preserve the offline report's frozen four-arm comparison, replay output,
  calibration availability semantics, and report-only status. No new model may
  become active.
- Extract coherent responsibilities, not arbitrary line fragments. Keep each
  affected or newly created runtime Python module at or below 450 logical
  lines. Update domain documentation only if an external responsibility
  boundary changes. Otherwise record why no documentation edit is needed.

## Tasks

### Task 1: Replace fixture hash stand-ins with deterministic safe IDs

**Files:**

- Modify: `backend/tools/phase90_learning_evaluation_fixture.json`
- Modify only if required by the typed fixture contract:
  `backend/handler/metadata/learning/phase90_arm_evaluation.py`
  or `backend/handler/metadata/learning/phase90_evaluator.py`

**Action:** Replace every `source_digest` and `target_digest` value currently
encoded as a `sha256:` plus a 64-character hexadecimal value with readable,
deterministic fixture identifiers such as `fixture-source-train-01` and
`fixture-target-held-02`. Preserve each equality, inequality, ordinal-candidate
relationship, exact-target expectation, and train/calibration/held-out split by
renaming repeated values consistently. Do not derive identifiers at runtime and
do not alter the fixture's semantic outcomes. Update a parser only if it
incorrectly assumes a cryptographic digest format; it must continue to require
non-empty strings and treat these fields as opaque privacy-safe identity tokens.

**Done:** The fixture contains no secret-like base64 or hash stand-ins, while
the same frozen identities and expected resolver/arm relationships remain
expressible through deterministic non-entropy IDs.

### Task 2: Extract Phase 90 evaluator calibration reporting

**Files:**

- Modify: `backend/handler/metadata/learning/phase90_evaluator.py`
- Create: `backend/handler/metadata/learning/phase90_calibration.py`

**Action:** Move the coherent report-only calibration responsibility from the
evaluator into `phase90_calibration.py`: eligibility selection, frozen-support
checks, bucket fitting, calibrated-value lookup, and reliability-bin reporting.
Keep replay ownership, fixture manifest validation, resolver invocation, arm
evaluation wiring, and final report assembly in `phase90_evaluator.py`. Define
a narrow value-based input contract for replay levels or outcomes so the new
module does not import evaluator-private classes or create a circular import.
Retain the existing report shape and the rule that an uncalibrated rank never
becomes a probability. Ensure both modules are at or below 450 logical lines.

**Done:** `phase90_evaluator.py` coordinates the frozen replay and report only,
`phase90_calibration.py` owns calibration-only calculations, and callers keep
the same `evaluate` and `replay_reference` interfaces and output semantics.

### Task 3: Extract provider-qualified target normalization from scan decisions

**Files:**

- Modify: `backend/handler/metadata/learning/scan_decision.py`
- Create: `backend/handler/metadata/learning/scan_decision_targets.py`
- Modify only if required by the extraction:
  `backend/handler/metadata/learning/scan_decision_models.py`

**Action:** Move the focused exact-link compatibility lookup and
provider-qualified personal/community target normalization into
`scan_decision_targets.py`. Keep their fail-open rules exactly intact: legacy
repository doubles remain supported, malformed references do not become
targets, multiple IDs for one provider stay ambiguous, and unsupported or
ambiguous Community references yield the same OPEN reasons. Leave
`ScanDecisionResolver` as the public orchestrator for state consistency,
caches, variants, exact/suggestion/OPEN construction, and ranking. Use module
functions with explicit inputs and outputs rather than exposing mutable state;
do not change downstream callers. Confirm both runtime modules are at or below
450 logical lines and document no architecture change when the extraction is
internal-only.

**Done:** `scan_decision.py` is within the gate, retains the existing public
resolver interface and decision behavior, and the new target module has one
coherent provider-qualified normalization responsibility.

## Verification

Run no tests or test suites. Run only the narrow static checks after reviewing
the final diff:

```bash
trunk check --scope security --no-fix \
  backend/tools/phase90_learning_evaluation_fixture.json \
  backend/handler/metadata/learning/phase90_evaluator.py \
  backend/handler/metadata/learning/phase90_calibration.py \
  backend/handler/metadata/learning/scan_decision.py \
  backend/handler/metadata/learning/scan_decision_targets.py
cd backend && uv run python -m compileall \
  handler/metadata/learning/phase90_evaluator.py \
  handler/metadata/learning/phase90_calibration.py \
  handler/metadata/learning/scan_decision.py \
  handler/metadata/learning/scan_decision_targets.py
wc -l backend/handler/metadata/learning/phase90_evaluator.py \
  backend/handler/metadata/learning/phase90_calibration.py \
  backend/handler/metadata/learning/scan_decision.py \
  backend/handler/metadata/learning/scan_decision_targets.py
git diff --check
git diff -- backend/tools/phase90_learning_evaluation_fixture.json \
  backend/handler/metadata/learning/phase90_evaluator.py \
  backend/handler/metadata/learning/phase90_calibration.py \
  backend/handler/metadata/learning/scan_decision.py \
  backend/handler/metadata/learning/scan_decision_targets.py \
  backend/handler/metadata/learning/scan_decision_models.py \
  docs/BACKEND_ARCHITECTURE.md
```

Expected: the scoped security check reports no fixture entropy finding, Python
compilation succeeds, all affected runtime modules meet the 450-line limit,
and the diff contains only the safe fixture replacement and behavior-preserving
responsibility extractions. No tests are created, altered, or run.

## Acceptance criteria

- All 13 fixture-only high-entropy findings are removed without suppression.
- The Phase 90 evaluator and scan decision resolver are each at or below 450
  logical lines through cohesive extractions.
- The active resolver and the report-only comparison retain their established
  interfaces and behavior.
- Narrow security, compile, size, and diff evidence is available without a
  test-suite run.
