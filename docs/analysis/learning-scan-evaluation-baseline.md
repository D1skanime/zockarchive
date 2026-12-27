# Learning scan evaluation baseline

`backend/tools/phase88_learning_evaluation.py` creates a deterministic,
offline observation for the current lexical reference ordering. It is a
developer measurement, not a scanner, provider, database, cache, browser or
production benchmark.

Run it only with a disposable directory:

```bash
TMPDIR="$(mktemp -d)" uv run python backend/tools/phase88_learning_evaluation.py \
  --output-dir "$TMPDIR/phase88-evaluation" --scale-profile all
```

The committed fixture declares revisions and a deterministic seed. Labels
distinguish proposals, independently confirmed records, corrections,
retractions and unresolved cases. Only confirmed/corrected held-out labels
contribute to metrics. Identities and related title/style families do not cross
train, calibration and held-out splits.

The output separates an exact-catalog-only baseline and lexical reference over
frozen candidates. It records recall, Top-1, Top-3, wrong assignments,
coverage, suggestions, open cases, sample counts and uncertainty. Exact catalog
matches are excluded from transfer. Scores are ordering values, never
calibrated probabilities.

The 100,000 and 500,000 profiles traverse bounded in-memory postings. p50/p95,
operation count, throughput and RSS are local comparison values, not a NAS,
database or production capacity claim. The initial comparison budgets retain a
fixed candidate cap and investigate same-condition p95 or RSS regressions above
20 percent. The 52 Game Boy entries remain an integration sample only.

Later phases need isolated-service evidence for snapshot reads, cache
invalidation, concurrent scans, asynchronous training and server-side list
pagination. This command makes no provider request, NAS scan or persistent
service connection.
