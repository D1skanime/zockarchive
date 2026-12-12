# Synthetic scan-learning scale measurement

`backend/tools/phase72_learning_measurement.py` is a deterministic, disposable
measurement of the local learning retrieval boundary. It generates 100,000
synthetic provider-qualified records in memory, builds a platform-local token
index and evaluates an exact context, a held-out spelling variation and a
sequel contrast. It writes one JSON observation beneath the supplied `TMPDIR`.

Run it only with a disposable directory, for example:

```bash
TMPDIR="$(mktemp -d)" uv run python backend/tools/phase72_learning_measurement.py \
  --output-dir "$TMPDIR/learning-measurement"
```

The command never reads configured application data, opens a database or
Valkey connection, accesses media storage, or calls a provider. It creates no
games, labels, cache entries or media in the application. Its JSON records the
synthetic population size, the posting and candidate bounds, retrieval and
ranking timings, process-memory observations, and the exact/generalization/
contrast outcomes. It is evidence that this controlled design avoids an
all-against-all rank pass. It is not a production latency, quality or error-rate
claim.

The measurement reads the production `MAX_CANDIDATES` constant as static source
text and loads only the pure local token-feature and ranker modules into a small
in-process projection. It does not import the configured application, so
synthetic evidence cannot be mistaken for manual learning evidence. Its held-out
spelling family is absent from the synthetic training examples. The sequel
contrast must stay open because a similarly named sequel has only one
independent context and explicit sequel conflicts remain visible.
