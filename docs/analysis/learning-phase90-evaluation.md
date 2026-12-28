# Phase 90 learning evaluation contract

## Purpose and scope

`backend/tools/phase90_learning_evaluation.py` writes one disposable,
fixture-only comparison report for the current learning decision contract. It
does not load deployment configuration, contact a service, read a game library,
call a provider, write durable application data, or activate a model. The
report is a reproducible offline observation, not a scan, operational, capacity,
quality-approval, or production claim.

Run the reviewed fixture only with an output directory below a disposable
`TMPDIR`:

```bash
TMPDIR="$(mktemp -d)" uv run python backend/tools/phase90_learning_evaluation.py \
  --output-dir "$TMPDIR/phase90-evaluation"
```

The command accepts no arbitrary fixture. Its report records `synthetic_only`,
the absence of external access and provider calls, no durable data write, rank
scores not being probabilities, and model activation being false. The output
file is `phase90-learning-evaluation.json` below the supplied output directory.

## Frozen comparison conditions

Every arm replays the same saved, immutable fixture through the current
`ScanDecisionResolver` contract. The manifest freezes the dataset and candidate
basis, deterministic seed, catalog generation, reference model version,
identity and edition-family boundaries, split assignment, and metric
definitions. Train, calibration and held-out records must remain independent by
each declared game identity, edition family, provider-source identity and
Community independence key. Reuse of any one of these within a different split
invalidates the comparison rather than filling a missing label.

The resolver result is recorded as exactly one of these existing outcomes:

- `exact`, a provider-qualified reference that still requires the existing
  provider validation path;
- `suggestion`, a reviewable rank ordering with an attributable reason; or
- `OPEN`, an intentionally non-assigning outcome that leaves conventional
  provider detection available.

The four reported arms are the frozen reference, no-transfer, eligible
personal-transfer, and eligible personal-plus-verified-Community-transfer.
For every run, the evaluator materializes immutable train-split records,
admits personal and Community evidence separately, and reports each exclusion
verdict. Experimental arm outcomes are derived from those admissions and the
protected-transfer veto before an ordinal candidate is retained. The
no-transfer arm has no admitted transfer evidence. Calibration and held-out
records never enter the transfer evidence pool. The reference arm remains the
actual current resolver replay, rather than an experimental replacement.
Eligible personal labels are independently confirmed corrections. A consciously
replaced target is a negative label only for that active, provenance-valid,
independent explicit replacement, even when its protected conflict explains
the replacement. The retained conflict still vetoes later transfer ranking.
Unchosen, proposed and unresolved alternatives stay unknown. Positive personal
records with protected conflicts remain excluded. Community evidence is
eligible only from an active approved generation with retained provenance,
independence and non-conflict checks. Personal evidence wins over Community
evidence. Retraction, withdrawal, conflict, rollback, or a protected-context
change immediately excludes derived evidence.

Protected conflict checks for platform, serial, sequel, region, language,
edition family and contradictory identity veto transfer. A similarity score
cannot override a veto. Exact catalog and alias matches are reported separately
and excluded from learned-transfer denominators, so repeat lookup success is
not counted as a transfer gain.

## Held-out metrics and report semantics

The held-out denominator contains only independent labelled cases that pass the
manifest eligibility rules. Each arm reports its denominator and sample count,
Top-1 and Top-3 success, precision, wrong-assignment rate, automatic coverage,
and exact, suggestion and OPEN counts. Counts and intervals accompany rates.
An unavailable denominator, slice or interval remains unavailable; the report
does not infer a result from an unlabelled alternative or a different arm.
Its training-admission section additionally exposes aggregate eligible explicit
negative-label counts by origin. It does not serialize source context, paths,
raw observations, candidate payloads, or direct assignments.

Rank values are ordering values only. The evaluator must not label an
uncalibrated rank as a probability. Report-only calibration fits a decision
mapping from the disjoint calibration split and measures only supported
held-out suggestions. Its record includes Brier score, reliability bins,
coverage and sample support. Thin or unsupported slices receive descriptive
safety levels and unavailable metrics, never an estimated confidence claim.

The fixture currently lacks sufficient support for a calibrated quality claim.
It therefore records calibration as unavailable rather than treating its sparse
rows as a probability model. The active resolver remains the frozen reference.
A candidate remains inactive until predeclared quality, error-risk and
calibration budgets exist, are met on suitable evidence, and a human later
approves activation.

## Active Learning comparison and review preparation

The fixture-only Active Learning comparison holds the review budget equal across
reasoned priority, seeded random ordering and simple uncertainty ordering. For
each policy it records effort per proposed case, effort per confirmed case,
independent held-out quality, and a representative non-queue slice. Priority
inputs are preparation for a future review workflow only: they create neither a
queue nor a label, and cannot infer a label from priority, order, or absence of
review.

The present fixture does not have the required support for a cross-platform
policy claim. Its policy results remain unavailable, rather than implying a
gain from one ordering. Review input remains bounded to attributable reasons,
conflict state, origin class, diversity and recurrence buckets, and version or
digest identifiers. It excludes raw source context, game-library paths,
provider payloads, credentials, direct assignments and probabilities.

## GB pilot boundary

The GB pilot is a bounded functional observation only. Two confirmations
enabled normal quick-scan identification of three previously unknown titles
from real LaunchBox catalog entries, with the correct IDs persisted. After
withdrawal, a fresh capture left all three titles OPEN.

This observation demonstrates the transferred naming pattern in that small
path. It is not part of an independent quality, calibration, throughput or load
denominator, and it does not validate the offline candidate model. It does not
authorize activation, a library migration, a provider bulk request, or a wider
scan.

## Open Root-owned evidence and UAT boundary

The following evidence is deliberately open and must not be substituted with
the saved fixture or the GB observation:

- 100,000 and 500,000 scale measurements, which are not started by this
  evaluation;
- bounded Dev-only, read-only real-library scans with a documented platform and
  limited selection of independent new titles;
- persisted provider-ID observation, confirmation and withdrawal handling on
  that approved selection; and
- unsafe-case behavior, including protected conflicts and attributable OPEN
  reasons, while source folders remain read-only.

Root records the later approved bounds, independent train/held-out separation,
revisions, fixture and catalog versions, provider policy, outcome counts,
persisted provider IDs, confirmation and withdrawal results, and unsafe-case
reasons. No game paths, ROM contents, credentials, raw provider responses or
private library details belong in the record. Until that work is explicitly
approved and completed, this document is a comparison contract and an
open-evidence record, not a Root UAT result.
