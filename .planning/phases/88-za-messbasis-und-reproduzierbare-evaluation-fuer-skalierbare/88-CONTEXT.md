# Phase 88: ZA Messbasis und reproduzierbare Evaluation fuer skalierbare Spielerkennung - Context

**Gathered:** 2026-12-27
**Status:** Ready for planning
**Mode:** Autonomous continuation of the human-approved job
**Job:** `261227-bb3c`

<domain>
## Phase Boundary

Create the reproducible, privacy-safe measurement foundation for later
learning, scalability and operator work. This phase delivers versioned
evaluation input, label provenance, identity-safe data splits, frozen-candidate
comparisons, bounded operational observations and synthetic scale profiles.
It does not change automatic matching behavior, scan a NAS library, call an
external metadata provider, start the persistent Dev stack, publish a package,
or create the later Intelligence Center or Community Management screens.
</domain>

<decisions>
## Implementation Decisions

### Evidence and privacy boundary
- Use existing confirmed examples and deterministic synthetic data by default.
  A missing read-only data source is reported as a data gap, never replaced by
  invented labels or live provider lookups.
- Keep ROM data, private filenames, paths, credentials and personal data out of
  committed datasets and reports. Record only safe, curated fixture identities
  and aggregate observations.
- Treat automatic suggestions as proposed outcomes, not ground truth. Preserve
  label origin and status for proposed, independently confirmed, corrected,
  retracted and unresolved cases.

### Evaluation contract
- Split training, calibration and held-out evaluation by game identity and
  related title/edition/style family. Account separately for provider or
  community-source dependence and exact catalog hits.
- Version the dataset, seed, candidate fixture, catalog generation and model
  state used by every run. Compare a frozen candidate run with an explicitly
  bounded optional live-probe interface, without making provider requests.
- Report recall, Top-1, Top-3, incorrect assignment rate, automatic coverage,
  suggestions, open cases, transfer, sample count and uncertainty. Never turn a
  rank score into a calibrated probability without evidence.

### Scale and operational baseline
- Extend the existing 100,000-entry in-process measurement instead of booting
  application services. Include deterministic 100,000 and 500,000 game
  profiles plus million-scale history/descriptions as workload descriptions or
  bounded synthetic projections.
- Measure and document p50/p95 where applicable, bounded candidate work,
  operation counts, throughput and RSS. Clearly distinguish synthetic results
  from real Dev or production observations.
- Establish initial budgets as comparison thresholds, not claims about NAS or
  production capacity. Later phases may change a data path only after an
  identical-condition comparison against this baseline.

### the agent's Discretion
- Choose compact data formats and command interfaces that follow existing
  Python developer-tool conventions, provided they remain deterministic,
  disposable and free of configured application connections.
- Derive safe fixtures from existing public-like synthetic titles and current
  confirmed examples, retaining documented limitations where independent labels
  are insufficient.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/tools/phase72_learning_measurement.py` already produces a
  deterministic, in-process 100,000-entry bounded-learning observation without
  importing configured application services.
- `backend/handler/metadata/learning/features.py` and `ranker.py` provide the
  pure local feature and ordering reference used by the existing measurement.
- `docs/analysis/learning-scan-synthetic-measurement.md` documents the present
  benchmark scope and its explicit non-production limits.

### Established Patterns
- Backend development tools belong in `backend/tools/`, accept a disposable
  output directory, avoid configured application imports and write bounded JSON
  evidence.
- The resolver fails open when learning state is missing or changes, and its
  rank score is not a probability.

### Integration Points
- Later optimization work starts at `ScanDecisionResolver` and its repository
  and community snapshot reads. Phase 88 observes these paths without changing
  their decision semantics.
- The existing Phase 72 measurement and the 2026-12-09 assignment analysis are
  the baseline references for later quality and cost comparisons.
</code_context>

<canonical_refs>
## Canonical References

- `docs/analysis/learning-scan-synthetic-measurement.md` - current safe
  100,000-entry synthetic measurement and interpretation boundary.
- `docs/analysis/crawler-metadata-misassignment-analysis-2026-12-09.md` -
  evidence limits, feature risks and conservative evaluation rationale.
- `backend/tools/phase72_learning_measurement.py` - existing reusable bounded
  measurement runner.
- `backend/handler/metadata/learning/scan_decision.py` - current observed
  decision boundary and cache placement.
- `backend/handler/scan_metadata_context.py` - scan resolver integration.
</canonical_refs>

<specifics>
## Specific Ideas

- The 52 Game Boy entries remain an integration sample, not a quality or scale
  dataset.
- Cover difficult and foreign-language source names, region/language markers,
  special characters, serials, sequels, editions and unknown titles in safe
  fixtures.
- Retain an untouched representative evaluation sample outside active-learning
  selection to avoid measuring only the difficult queue.
</specifics>

<deferred>
## Deferred Ideas

- Cache and query-path optimization belongs to Phase B.
- Probabilistic matching, calibration activation and active-learning selection
  belong to Phase C.
- Intelligence Center and Community Management APIs and interfaces belong to
  Phases D and E.
- Real NAS scans, persistent Dev data mutation, browser UAT, comprehensive
  regressions and post-acceptance tests are outside this phase.
</deferred>
