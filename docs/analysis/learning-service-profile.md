# Learning service profile

## Purpose and evidence boundary

This protocol measures the existing learning-assisted scan decision service
path. It is the Phase 89 service-path baseline, not a capacity claim and not a
replacement for Phase 88. Phase 88 is a deterministic, in-process synthetic
comparison and must always be reported separately from this isolated MariaDB
and cache observation.

The runner invokes the existing `ScanDecisionResolver` through
`_resolve_learning_decision()` before provider processing. Provider outcomes
are frozen local values only. The runner must never call a provider, inspect a
ROM path, scan the NAS, or use Dev, UAT, or production data.

## Reviewed profile contract

`backend/tools/phase89_learning_service_profile_fixture.json` is versioned
and defines 100k and 500k profiles. Each profile includes games, localized
descriptions, active confirmations, retractions, contradictory evidence,
community generations, long histories, token fan-out, concurrent scan workers
and bounded repository-probe samples. The fixture carries no ROM names, paths,
identifiers, provider URLs, credentials, or raw provider responses.

The same fixture fixes these limits for every comparable observation:

| Boundary          |         Limit |
| ----------------- | ------------: |
| CPU time          | 3,600 seconds |
| Runtime           | 5,400 seconds |
| RSS               |         4 GiB |
| Cache entries     |       200,000 |
| Cache bytes       |       256 MiB |
| Response          |        64 KiB |
| Structured report |         1 MiB |

Each report carries the selected scale's complete profile volume and the full
reviewed limits. Its explicit output bounds include the maximum response and
structured-report sizes. The safe host record is limited to CPU count,
architecture, physical-memory total when exposed by the platform, OS
family/release, Python version, and selected installed dependency names and
versions. It never contains a CPU model, environment variable, service
configuration, credential, connection string, private path, ROM name, provider
URL/response, or arbitrary dependency metadata. Do not infer NAS or production
capacity from either profile.

## Isolated-service requirements

The profile needs a disposable MariaDB schema beginning `za_phase89_` and a
cache namespace beginning `za:phase89:`. The service configuration must include
the literal marker `phase89-isolated-service-profile`; the runner rejects an
absent marker, inherited connection overrides, unmarked services, unsafe output
paths, and schema or namespace names outside those prefixes.

The harness is responsible for provisioning a private network and temporary
services. It must provide frozen/local scan source rows and a bounded
`MetadataLearningRepository.active_links(limit=50, is_admin=True)` repository
probe. This is a separately named repository read, not a UI endpoint, browser
request, or resolver invocation. It must not expose a service port beyond the isolated harness. The
runner does not start, stop, reset, or delete services.

## Required measurements

For each scale, retain a JSON report containing:

- selected resolver-source revision, fixture version and isolated IDs;
- normalized SQL fingerprints, statement counts and supported `EXPLAIN`
  output, without values or credentials;
- p50/p95 scan-decision latency, scan-only decision throughput, and independent
  repository-read p50/p95. The scan and repository workloads are released from
  one barrier, persist their monotonic start/finish windows and scheduled and
  completed counters, and must have a positive intersection. Throughput is
  completed scan decisions divided only by the scan-window duration, excluding
  setup, barrier wait, repository-only tail work and report persistence;
- peak RSS, queue counts, and an oldest-job age only when available. Empty or
  unavailable age is `null` with the stable `empty` or `unavailable` status;
- separate `decisions` and `query_variants` cache reports, each with hits,
  misses, evictions, resets, current/peak entries, current/peak accounted
  bytes, entry/byte limits, and policy failures, labeled as native resolver
  telemetry or the main compatibility adapter;
- the safe host/dependency identity record, runtime, response-size bound, and
  report-size bound; and
- an explicit `open_proof_reason` when a service observation was not obtained.

An incomplete service proof must remain open. It cannot be filled with Phase
88 values or a local estimate.

The fixture's `required_report_fields` is a dotted-path contract rather than a
display checklist. The profiler validates every declared top-level and nested
path immediately before persisting JSON, so a missing scale volume, limit,
telemetry counter, queue status, safe host fact, or output bound fails closed.
The report keeps separate `decisions` and `query_variants` telemetry, SQL
fingerprints/plans, latency, throughput, RSS, CPU/resource budgets, workload
windows/counters and the open-proof marker. Invalid counts, timestamps or zero
overlap fail the report before persistence.

## Root-only baseline and after-comparison handoff

No approved disposable MariaDB/cache harness is available to this job, so no
service reading is claimed here. The immutable main baseline is
`44262e34b8caf1276f7f41c1001469d564c5172a`; the branch runner revision is
`b69340038876edc5f8df23450b7e952e0da3b428`. The runner was not invoked because this job has no approved
isolated service configuration, credentials, or temporary checkout archive.
Root must run both observations with the same harness, fixture, schema/cache
naming convention, hardware and workload:

1. Create a detached, read-only temporary checkout of main revision
   `44262e34b8caf1276f7f41c1001469d564c5172a`. Do not switch this shared
   checkout. The supplied branch tool validates that checkout's `HEAD` before
   importing its `handler` modules; it does not modify the selected tree.
2. Provision a private harness with an ephemeral schema named
   `za_phase89_<nonce>` and cache namespace `za:phase89:<nonce>:`. Supply a
   JSON service configuration containing the required isolation marker and no
   durable endpoint.
3. Seed only the reviewed 100k or 500k profile through the harness. Freeze all
   provider seams locally and export the harness identity, schema name, cache
   namespace, seed revision and hardware record.
4. From the branch that supplies the profiler, set `TMPDIR` to a disposable
   directory and run `uv run --project backend python
backend/tools/phase89_learning_service_profile.py --fixture
backend/tools/phase89_learning_service_profile_fixture.json --source-checkout
<read-only-main-checkout> --source-revision
44262e34b8caf1276f7f41c1001469d564c5172a --service-config
<local-service-config.json> --output-dir "$TMPDIR/main-before" --scale 100k`.
   Repeat for 500k and attach both reports. The main result is labeled
   `main_compatibility_adapter` and `comparison_diagnostics.telemetry_mode` is
   `compatibility_only`, because its plain dictionaries do not expose native
   `cache_metrics()` telemetry. This profiler-owned adapter does not modify
   main and is not evidence that main enforces the branch cache bounds.
5. Recreate the identical disposable schema/cache profile, without reusing
   persistent data, for the branch-after reading. Invoke the same supplied tool
   with a detached read-only checkout of the final branch revision in both
   `--source-checkout` and `--source-revision`, with
   `--output-dir "$TMPDIR/branch-after"`. Attach both reports. The Phase 89
   resolver result is labeled `native_bounded_cache`, its comparison diagnostic
   is `native_bounded`, and it serializes its two `cache_metrics()` objects
   unchanged. Cache figures may be rendered only inside their matching
   telemetry mode, never as equivalent native comparisons.
6. Export the four bounded JSON reports, SQL plan exports and harness manifest.
   Redact no report field by adding raw private data: the runner already stores
   only fingerprints and summarized metrics.
7. Tear down the isolated harness using its owner procedure, then verify that
   the temporary schema, namespace and output directory are gone.

The four reports, main-before and branch-after for 100k and 500k, remain
**OPEN** until Root uses the separately approved disposable harness. Later
plans must not choose an index, cache, projection or batch change until Root
attaches those observations or explicitly records an approved replacement.

## 2026-12-28 executed smoke admission outcome

The current harness performs an actual profile only after it has provisioned a
nonce-owned internal network, MariaDB, Valkey and runner, migrated the selected
database, seeded it, and persisted the profiler report. Each source gets a
fresh fixture and service lifecycle. `PROVISIONED`, `SEEDED`, `MEASURED` and
`CLEANED` are distinct manifest states. Cleanup is `CLEANED` only after the
matching containers and network are absent.

On 2026-12-28 the foreground smoke invocation validated detached immutable
main and captured branch revisions plus all local images, then stopped at its
selected smoke admission check before any service resource was created. Docker
managed storage reported `0` free bytes; the smoke needs 536,870,912 bytes.
Its value-free manifest is `OPEN` with `smoke disk bound`. It is not a measured
row, and it contains no SQL, cache, decision, API, scan, throughput, CPU or RSS
claim. The temporary checkout and invocation root were removed after reading
the manifest.

Consequently the smoke rows and all 100k/500k rows remain OPEN. The next run
may attempt only smoke after Docker managed storage has at least 512 MiB free.
It uses the observed smoke table/index growth plus the documented reserve to
decide 100k, then applies an independent bound before 500k. Description
history is a separate profile because the resolver read path does not query it.
Phase 88 remains a synthetic comparator only.
