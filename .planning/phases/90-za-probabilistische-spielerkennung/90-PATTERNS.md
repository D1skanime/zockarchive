# Phase 90: ZA Probabilistische Spielerkennung - Pattern Map

**Mapped:** 2026-12-28
**Files analyzed:** 9 planned files or file areas
**Analogs found:** 9 / 9

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
| --- | --- | --- | --- | --- |
| `backend/tools/phase90_learning_evaluation.py` | offline evaluation tool | batch, transform | `backend/tools/phase88_learning_evaluation.py` | exact |
| `backend/tools/phase90_learning_evaluation_fixture.json` | versioned fixture/config | batch input | `backend/tools/phase88_learning_evaluation_fixture.json` | exact |
| `backend/handler/metadata/learning/phase90_contracts.py` | immutable model/value objects | transform | `scan_decision_models.py` | role-match |
| `backend/handler/metadata/learning/phase90_evidence.py` | eligibility and provenance policy | transform | `evidence_lifecycle.py`, `evidence_merge.py` | exact responsibility split |
| `backend/handler/metadata/learning/phase90_evaluator.py` | pure four-arm evaluator and calibration reporting | batch, transform | `ranker.py`, `phase88_learning_evaluation.py` | role-match |
| `backend/handler/metadata/learning/phase90_review_inputs.py` | privacy-safe uncertainty/review projection | transform | `scan_decision_models.py` | role-match |
| `docs/BACKEND_ARCHITECTURE.md` | architecture documentation | documentation | existing metadata-learning sections | exact |
| `docs/analysis/learning-phase90-evaluation.md` | evaluation contract/documentation | documentation | `docs/analysis/learning-scan-evaluation-baseline.md` | exact |
| `docs/analysis/learning-phase90-root-uat-handoff.md` | Root-owned Dev-only procedure | workflow documentation | `docs/analysis/learning-phase89-uat-handoff.md` | exact |

The names for the focused Phase 90 Python modules are planning boundaries, not a
second runtime resolver. Keep each under the 500-line repository guideline.
They must be pure fixture/evaluation code and must not be imported by
`scan_metadata_context.py` or activate a new scanner path.

## Pattern Assignments

### `backend/tools/phase90_learning_evaluation.py` (offline evaluator, batch transform)

**Analog:** `backend/tools/phase88_learning_evaluation.py`

Copy its standalone standard-library runner shape: explicit fixture input,
output constrained below `TMPDIR`, JSON-only output, and no application config,
service, provider, or game-file access. Lines 1-5 establish the boundary and
lines 38-47 enforce it.

```python
def output_directory(raw: str) -> Path:
    """Restrict evidence output to the caller's disposable directory."""
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        raise ValueError("TMPDIR must name a disposable output directory")
    root, destination = Path(tmpdir).resolve(), Path(raw).resolve()
    if destination != root and root not in destination.parents:
        raise ValueError("--output-dir must be below TMPDIR")
    destination.mkdir(parents=True, exist_ok=True)
    return destination
```

Use the parse, validate, calculate, serialize sequence from lines 240-300.
Phase 90 must remove the Phase 88 scale-profile options rather than expose
100k/500k execution. Its methodology block must retain value-free, explicit
negative claims in the style of lines 260-282:

```python
"methodology": {
    "synthetic_only": True,
    "production_claim": False,
    "services_contacted": [],
    "provider_calls": 0,
    "durable_data_written": False,
    "rank_scores_are_probabilities": False,
},
```

**Plan ownership:** 90-01 freezes input/reference data; 90-03 owns the
four-arm report; 90-04 adds calibration and review-input output; 90-06 invokes
only typecheck/lint/build and writes no evaluation claim not produced by a
bounded fixture run.

### `backend/tools/phase90_learning_evaluation_fixture.json` (versioned fixture, batch input)

**Analog:** `backend/tools/phase88_learning_evaluation_fixture.json`, validated
by `phase88_learning_evaluation.py` lines 50-125.

Extend the existing fixture, not a parallel data source. Preserve its required
top-level version tuple (`dataset_version`, `seed`, `candidate_revision`,
`catalog_generation`, `model_reference`) from lines 53-60. Add data-only fields
for provider namespace, game identity, edition family, source context digest or
safe synthetic key, independence key, origin, lifecycle state, local/community
generation tokens, aliases, conflict facts, and arm eligibility.

Keep the split guard structural. The current precedent rejects duplicate IDs and
cross-split families (lines 63-101). Phase 90 must additionally reject a
shared game identity, edition family, provider/source identity, or Community
independence key between train, calibration, and held-out partitions. It must
keep exact catalog and alias rows as separately labeled strata, never transfer
successes.

### `backend/handler/metadata/learning/phase90_contracts.py` (immutable contracts, transform)

**Analog:** `backend/handler/metadata/learning/scan_decision_models.py`

Use frozen dataclasses and vocabulary-bearing enums, as at lines 13-79. The
contract should carry safe, reproducible observation fields, not ORM rows or
provider payloads. Copy the rank/probability distinction from lines 50-60:

```python
@dataclass(frozen=True)
class RankedCandidateEvidence:
    """One ordered candidate explanation, where rank is not a probability."""

    target: ProviderQualifiedTarget
    source_context: str
    selected_title: str
    rank: float
    independent_evidence_count: int
    features: MatchFeatures
    reasons: tuple[str, ...]
```

Phase 90 equivalents should model arm manifests, eligibility verdicts,
evaluation strata, calibration availability, and review-input reason codes.
Keep rank separate from calibrated probability. Do not modify the scanner's
`ScanDecision` API for an offline report-only experiment.

### `backend/handler/metadata/learning/phase90_evidence.py` (eligibility/provenance policy, transform)

**Analogs:** `evidence_lifecycle.py` and `evidence_merge.py`

Personal eligibility copies the lifecycle's authoritative-event pattern.
`LearningEvidenceLifecycle.rebuild()` selects only active `CONFIRM` events
(lines 93-113), rebuilds projections before advancing its authority version
(lines 93-100, 137-147), and `training_examples()` permits a negative only for
an explicit replacement (lines 152-176). Preserve that exact distinction:

```python
chosen = event.features.get("chosen_features")
if isinstance(chosen, dict):
    examples.append(TrainingExample(MatchFeatures.from_dict(chosen), True))
rejected = event.features.get("replaced_features")
if event.replaced_id is not None and isinstance(rejected, dict):
    examples.append(TrainingExample(MatchFeatures.from_dict(rejected), False))
```

Community eligibility must be read-only and lower priority. Mirror
`LearningEvidenceMerger.snapshot()` at lines 66-85 and `_community()` at lines
108-155: obtain active-generation snapshots, apply retraction independence keys,
deduplicate by independence key, and preserve generation/projection/validity
tokens. Preserve personal precedence via `_contradicts()` (lines 263-277).
The Phase 90 pure policy returns exclusion reasons for retracted, conflicted,
rolled-back, ineligible, or non-independent rows. It must not mutate either
source, recreate their projections, or make a withdrawn row eligible again.

### `backend/handler/metadata/learning/phase90_evaluator.py` (four-arm comparison/calibration, batch transform)

**Analogs:** `ranker.py` and `phase88_learning_evaluation.py`

Treat `LocalLearningRanker` as the frozen reference: retain
`LocalLearningRanker.version` (line 47), fit only supplied examples (lines
63-95), and preserve its stated uncalibrated ordering contract (lines 35-45).
The new evaluator can instantiate/freeze the same ranker for all arms, but it
must not write `MetadataLearningModelState`, call lifecycle rebuild, or replace
the resolver state.

Use the evaluator metric pattern from `phase88_learning_evaluation.py` lines
153-212. All four arms consume the same held-out eligible denominator and
frozen candidate basis. Maintain counts next to rates, 95% interval support via
`interval()` (lines 142-150), candidate recall, Top-1, Top-3, precision,
wrong assignments, exact/suggestion/OPEN counts, and exact/alias exclusions.

Calibration is a separate mapping fit only on the `calibration` split, evaluated
only on `held_out`, and must emit unavailable/descriptive safety status when
minimum support is unmet. It may produce Brier/reliability-bin/coverage/sample
fields only for a calibrated decision. It must never relabel the raw rank in
`RankedCandidateEvidence.rank` as a probability.

### `backend/handler/metadata/learning/phase90_review_inputs.py` (review projection, transform)

**Analog:** `scan_decision_models.py` plus resolver reason construction in
`scan_decision.py` lines 292-374.

Project only review-ready, privacy-safe fields: bounded candidate count, rank
separation, reason codes, conflict flags, origin category, independence key or
safe bucket, model/catalog tokens, candidate-cap state, and novelty/diversity
buckets. Use the serialization discipline in `ScanDecision.as_dict()` lines
98-111: source context becomes a digest and the result exposes bounded audit
fields. Do not retain raw paths, raw provider responses, ROM names, or personal
identifiers.

The resolver's fail-open reasons are the source vocabulary. Copy the guarded
ordering from `scan_decision.py` lines 292-374: conflict reasons dominate;
insufficient independent evidence, incomplete candidates, lack of competition,
dominating alternatives, and insufficient separation remain OPEN. These review
inputs are not a queue, endpoint, or activation mechanism.

### `docs/BACKEND_ARCHITECTURE.md` and `docs/analysis/learning-phase90-evaluation.md` (architecture and evaluation documentation)

**Analogs:** existing metadata-learning architecture section around lines
745-846 of `docs/BACKEND_ARCHITECTURE.md`, and
`docs/analysis/learning-scan-evaluation-baseline.md`.

Update the architecture narrative in the existing learning section, rather than
duplicating it elsewhere. Document ownership boundaries: lifecycle owns active
personal evidence, Community projection owns approved/revocable provenance,
the resolver remains active reference and fail-open gate, and Phase 90 is
offline/report-only. The evaluation document owns frozen conditions, four-arm
metric definitions, exact/alias separation, calibration limits, GB-pilot
boundary, open evidence, and no-activation conditions.

### `docs/analysis/learning-phase90-root-uat-handoff.md` (Root UAT handoff)

**Analog:** `docs/analysis/learning-phase89-uat-handoff.md`

Follow its explicit non-authorization lead (lines 1-13) and evidence-status
table. Phase 90's document must give Root a Dev-only, read-only procedure but
must not trigger it: named limited platform selection, independent new titles,
read-only source confirmation, persisted provider-ID observation, confirmation,
withdrawal, unsafe-case reasons, frozen versions, and immediate stop on a
provider error. Explicitly prohibit full-library scans, provider mass calls,
private paths, ROM names, credentials, and 100k/500k claims. Keep the GB pilot
as the stated three-title functional observation, excluded from independent
quality/calibration/load denominators.

## Shared Patterns

### Scanner and activation isolation

**Source:** `backend/handler/scan_metadata_context.py`, lines 42-74.

```python
try:
    decision = _SCAN_DECISION_RESOLVER.resolve(
        repository=MetadataLearningRepository(), source=source
    )
except Exception:  # noqa: BLE001 - learning must not interrupt a scan
    decision = ScanDecision(..., reasons=("learning_state_unavailable",))
```

Apply: no Phase 90 implementation may alter this active seam or introduce a
new automatic assignment path. The evaluator operates on frozen fixture data.

### Protected conflict gate and OPEN fallback

**Source:** `backend/handler/metadata/learning/ranker.py`, lines 134-161;
`scan_decision.py`, lines 332-362.

Apply: serial, sequel, edition, region, and language conflicts veto ranking;
the evaluator reports the reason and classifies the result OPEN. Similarity can
not outweigh a protected mismatch.

### Evidence versioning and revocation

**Source:** `evidence_lifecycle.py`, lines 93-147; `evidence_merge.py`, lines
43-62 and 108-155.

Apply: every arm manifest includes personal derived-state/model version and
Community generation/projection/validity tokens. Reject a mismatch, retraction,
withdrawal, conflict, or rollback before fitting or metric aggregation.

### Privacy-safe reporting

**Source:** `scan_decision_models.py`, lines 98-111;
`phase88_learning_evaluation.py`, lines 260-286.

Apply: reports contain only safe fixture IDs/digests, version fields, counts,
codes, and bounded metric data. Runtime output belongs under `TMPDIR`; committed
documentation contains no private source paths, ROM names, provider payloads,
credentials, or resolved environment values.

## No Analog Found

| File/Concern | Role | Data Flow | Guidance |
| --- | --- | --- | --- |
| Four-arm comparative manifest | evaluation configuration | batch | New composition, but build from the Phase 88 fixture header and split guard. |
| Calibration safety-level schema | evaluation/report contract | transform | New report-only contract; use frozen dataclasses and mark unsupported slices unavailable. |
| Active Learning priority-input tuple | review projection | transform | New offline projection only; preserve resolver reasons and safe serialized fields. |

## Metadata

**Analog search scope:** `backend/handler/metadata/learning/`,
`backend/handler/scan_metadata_context.py`, `backend/tools/`, `docs/analysis/`,
`docs/BACKEND_ARCHITECTURE.md`, `docs/METADATA_CATALOG.md`

**Files scanned:** 12
**Pattern extraction date:** 2026-12-28
