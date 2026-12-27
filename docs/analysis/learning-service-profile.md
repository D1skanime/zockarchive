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
and bounded UI-read samples. The fixture carries no ROM names, paths,
identifiers, provider URLs, credentials, or raw provider responses.

The same fixture fixes these limits for every comparable observation:

| Boundary          |         Limit |
| ----------------- | ------------: |
| CPU time          | 3,600 seconds |
| Runtime           | 5,400 seconds |
| RSS               |         4 GiB |
| Cache entries     |       200,000 |
| Cache bytes       |       256 MiB |
| UI response       |        64 KiB |
| Structured report |         1 MiB |

Each report carries the selected scale's complete profile volume and the full
reviewed limits. Its explicit output bounds include the maximum UI response and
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
services. It must provide frozen/local scan source rows and a bounded UI-read
probe. It must not expose a service port beyond the isolated harness. The
runner does not start, stop, reset, or delete services.

## Required measurements

For each scale, retain a JSON report containing:

- selected resolver-source revision, fixture version and isolated IDs;
- normalized SQL fingerprints, statement counts and supported `EXPLAIN`
  output, without values or credentials;
- p50/p95 scan-decision latency, decision throughput and bounded UI-read p50/p95
  while concurrent scans run;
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
fingerprints/plans, latency, throughput, RSS, and the open-proof marker.

## Root-only baseline and after-comparison handoff

No approved disposable MariaDB/cache harness is available to this job, so no
service reading is claimed here. The immutable main baseline is
`44262e34b8caf1276f7f41c1001469d564c5172a`; the branch runner revision is
`edcc3aae4`. The runner was not invoked because this job has no approved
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
   `main_compatibility_adapter`, because its plain dictionaries do not expose
   native `cache_metrics()` telemetry.
5. Recreate the identical disposable schema/cache profile, without reusing
   persistent data, for the branch-after reading. Invoke the same supplied tool
   with a detached read-only checkout of the final branch revision in both
   `--source-checkout` and `--source-revision`, with
   `--output-dir "$TMPDIR/branch-after"`. Attach both reports. The Phase 89
   resolver result is labeled `native_bounded_cache` and serializes its two
   `cache_metrics()` objects unchanged.
6. Export the four bounded JSON reports, SQL plan exports and harness manifest.
   Redact no report field by adding raw private data: the runner already stores
   only fingerprints and summarized metrics.
7. Tear down the isolated harness using its owner procedure, then verify that
   the temporary schema, namespace and output directory are gone.

The four reports, main-before and branch-after for 100k and 500k, remain
**OPEN** until Root uses the separately approved disposable harness. Later
plans must not choose an index, cache, projection or batch change until Root
attaches those observations or explicitly records an approved replacement.
