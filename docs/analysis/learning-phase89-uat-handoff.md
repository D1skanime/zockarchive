# Phase 89 learning UAT handoff

## Purpose and non-authorizations

This handoff gives Root a bounded way to assess the learning-assisted scan read
path. It does not authorize a NAS scan, provider request, browser automation,
deployment, queue operation, persistent Dev/UAT/production mutation, or a new
test. Root may inspect the documented code path and, only when separately
approved, collect the open service proof with the disposable harness defined in
[learning-service-profile.md](learning-service-profile.md).

The scan path remains conservative: `ScanDecisionResolver` runs before provider
processing, can supply only a provider-qualified target, and returns OPEN when
it cannot form one coherent local and Community authority observation. OPEN
does not assign a ROM and lets conventional provider detection continue.

## Evidence status

| Evidence source                                   | What it establishes                                                                                                                           | Status                             | What it does not establish                                                         |
| ------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------- | ---------------------------------------------------------------------------------- |
| Phase 89 source inspection and static compilation | Bounded cache limits, token-first cache eligibility, transactional local lifecycle, and attributable OPEN fallback are implemented.           | Completed isolated code evidence   | It is not a MariaDB, cache, queue, worker, UI, NAS, or capacity observation.       |
| Phase 89 isolated service profile                 | Four comparable MariaDB/Valkey readings: main-before and branch-after at 100k and 500k, with overlapping scans and separate repository reads. | **OPEN unless each report exists** | Do not infer its missing readings from static inspection or any other profile.     |
| Phase 88 evaluation baseline                      | Repeatable in-process synthetic quality and scale comparator with frozen candidates.                                                          | Completed, separate baseline       | It is not an isolated service, provider, NAS, queue, or production capacity claim. |

### Neu/geändert

- The resolver's decision and query-variant caches are independently bounded to
  100,000 entries and 128 MiB, with process-local hit, miss, eviction, reset,
  policy-failure, and peak-use counters.
- Cache identity now includes platform, normalized source context, local
  derived-state and model versions, and the full Community generation,
  projection, exact-reference, and validity token set. Variant identity also
  contains provider and variant index.
- Personal confirmation, correction, and retraction replace the derived
  projection in the authority transaction before `derived_state_version`
  advances. The resolver repeats local and Community observations before use.

### Nur umgestellt

- No query, projection, batch, migration, provider behavior, or storage index
  was changed because the required isolated profile evidence is still absent.
- No durable learning rebuild job was introduced. The existing synchronous
  lifecycle remains the authority boundary until a later revision-bound
  recovery proof supports an existing-job-backed alternative.
- Phase 88 values remain a synthetic baseline only. They were not reclassified
  as service or NAS evidence.

### Root service-profile invocation boundary

For the still-open 100k and 500k proof, Root runs the supplied branch profiler
described in [learning-service-profile.md](learning-service-profile.md), not a
missing tool from immutable main. It imports a detached read-only checkout only
after its requested revision matches that checkout's `HEAD`. A main-before
report therefore labels its two cache reports `main_compatibility_adapter`; it
is bounded in-process compatibility telemetry for main's plain dictionaries,
not native instrumentation. A final branch-after report labels the same two
objects `native_bounded_cache` and uses
`ScanDecisionResolver.cache_metrics()` directly. The compatibility adapter's
counters are synchronized process-local telemetry, while branch-after
`cache_metrics()` remains native telemetry. In either report, decisions
and query variants must separately provide hit, miss, eviction, reset,
current/peak entry, current/peak accounted-byte, limit, and policy-failure
values. Redis service or queue observations remain separate from these reports.

The main adapter is diagnostics only, not a main product change or evidence of
native bounds. Cache figures must not be compared across the compatibility-only
and native-bounded telemetry modes. Valkey service and queue observations stay
separate from both cache measurements.

### Required report matrix

| Report              | Required source revision                                  | Scale | Status without a persisted report |
| ------------------- | --------------------------------------------------------- | ----- | --------------------------------- |
| `main-before-100k`  | immutable main `44262e34b8caf1276f7f41c1001469d564c5172a` | 100k  | OPEN                              |
| `branch-after-100k` | execution-captured branch revision                        | 100k  | OPEN                              |
| `main-before-500k`  | immutable main `44262e34b8caf1276f7f41c1001469d564c5172a` | 500k  | OPEN                              |
| `branch-after-500k` | execution-captured branch revision                        | 500k  | OPEN                              |

Every row uses the same fixture revision, frozen-local provider mode, image
digests, service configuration shape, hardware and concurrency for its scale.
Phase 88 stays a separate synthetic comparator and cannot fill an OPEN row.

## Root UAT checklist

Perform these checks only against source inspection or an explicitly approved,
private disposable MariaDB/cache harness. Do not create or run tests before a
separate authorization. Do not use a NAS mount, existing Dev/UAT/production
data, a provider, a browser automation session, or a deployed service.

| Check                        | Safe observation                                                                                                  | Expected result                                                                                                | Required evidence                                                                                                                                      |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Concurrent scan reads        | In the disposable harness, hold a bounded concurrent scan/UI workload while reading the same source context.      | Each decision is provider-qualified under one stable token set, or OPEN. No direct ROM assignment is produced. | Run ID, profile/fixture version, worker count, source-context digest, decision level/reason, local and Community tokens, scan/UI p50/p95, query count. |
| Immediate local correction   | Record the before state, apply a scoped correction only in the disposable profile, then read again.               | The old local cache identity is unreachable. The new coherent projection is used or the decision is OPEN.      | Before/after event and derived-state versions, target provider/ID hashes, cache metrics, decision reason, timestamps.                                  |
| Retraction                   | Retract one disposable confirmation and repeat the same bounded read.                                             | The retracted target is absent from exact links and candidates. Any unstable observation is OPEN.              | Retraction event, before/after versions, projection row counts, decision reason, transaction duration.                                                 |
| Community rollback           | Activate then roll back only a disposable Community generation.                                                   | A changed generation/projection/validity token prevents reuse of the earlier entry.                            | Generation and projection tokens, validity boundary, decision reason, cache metrics.                                                                   |
| Contradictory or stale state | Introduce only the reviewed contradictory or stale fixture state.                                                 | The merger excludes invalid Community evidence; unavailable or incoherent state produces OPEN.                 | Fixture case ID, local/Community token snapshots, OPEN reason, conventional-detection continuation.                                                    |
| Version change               | Use the reviewed local model-version transition in the disposable fixture.                                        | The resolver rebuilds or observes a coherent new version; a mixed read returns `learning_state_changed`.       | Old/new model and derived-state versions, decision level/reason, rebuild duration.                                                                     |
| Process restart              | Restart only the disposable resolver process, then repeat a bounded read.                                         | Cache starts empty; it is refilled only after fresh authority reads.                                           | Process/run IDs, reset and cache counters, authority tokens, decision result.                                                                          |
| Queue backlog                | Record a simulated or existing approved harness backlog without dispatching production work.                      | The synchronous implementation remains available; a future stale or incomplete derived state must be OPEN.     | Queue depth/age, job/revision identity if present, decision reason, scan latency.                                                                      |
| Worker or service failure    | Interrupt only an approved disposable dependency or observe its controlled failure.                               | `learning_state_unavailable` or another attributable OPEN result leaves conventional detection available.      | Failure injection/observation, dependency identity, OPEN reason, conventional-detection result, recovery timestamp.                                    |
| Conventional fallback        | For every OPEN case above, observe the existing normal provider detection seam with frozen local provider values. | The scan continues without a learned target and preserves valid provider-qualified handling.                   | OPEN reason, frozen-provider scenario ID, provider validation outcome, no-assignment assertion.                                                        |

## OPEN acceptance and report requirements

OPEN is acceptable when it prevents an incoherent or unproven learning result.
Expected reasons include `missing_source_context`, `missing_learning_state`,
`learning_state_unavailable`, `learning_state_changed`,
`community_snapshot_changed`, `candidate_cap_reached`,
`missing_ranker_state`, `no_compatible_candidate`, `no_rank_competitor`,
`insufficient_independent_evidence`, `dominated_by_alternative`,
`insufficient_rank_separation`, `unsupported_provider`,
`ambiguous_community_reference`, and `invalid_community_reference`. A new,
unknown reason is evidence to investigate, not an automatic acceptance.

For each completed or open row, Root records: completed/open status and owner;
UTC start/end; main-before and branch-after revisions; fixture/profile version;
harness, schema, cache namespace, and frozen-provider identities; complete
selected-scale volume and reviewed limits; safe CPU count, architecture,
physical memory when exposed, OS family/release, Python and selected dependency
identities; CPU, runtime, RSS, response/report bounds, and per-cache telemetry
source, counters, and limits; decision levels/reasons; authority tokens; query
fingerprints and value-free plans; latency, throughput, separate decisions and
query-variants metrics, queue counts, and conditionally available queue age;
the open-proof marker; and any rollback or recovery outcome. Empty or
unavailable queue age is `null` with a stable status, never a fabricated
number. Reports must exclude credentials, environment variables, service
configuration, connection strings, private paths, ROM names, personal data, raw
provider data, provider URLs, and arbitrary dependency metadata.

The four 100k/500k main-before and branch-after reports, plus every Root
service/UAT observation, remain **OPEN** until the separately approved
disposable harness is used. Do not substitute Phase 88 synthetic values, a
local estimate, or an unbounded scan for the missing service proof.

## Isolated-harness smoke outcome, 2026-12-28

The foreground harness now invokes the actual profiler between migration/seed
and cleanup, with a separate fresh main-before and branch-after source row.
It records observed resolver decisions and SQL fingerprints from profiler
execution, not the seed case list. The seed uses the same scale-prefixed source
keys as the resolver, and its retracted link is inactive before observation.

The executed smoke invocation measured the immutable main baseline and branch
revision `0378a7e49f9a4ab02b96224c1db0395243af1c4e` on separate fresh internal
MariaDB/Valkey rows. Both profiler reports observed exact hits and an OPEN miss;
both rows are `MEASURED`, and their owned containers and network are
`confirmed_absent` after cleanup. The retained value-free manifest records
1,638,400 data bytes and 5,324,800 index bytes for each smoke schema.

The 100k/500k, HTTP/API and complete scan-job-parallel claims remain OPEN.
This tool measures resolver and repository reads only, so it does not fill
those service or NAS evidence gaps.

The four smoke cases are now contract-checked from the actual seeded rows. The
retracted case has zero exact links and candidates, the exact case has one exact
link, the candidate case has two candidates and zero exact links, and the miss
has neither. Both main and branch observed these values. The candidate result
is intentionally OPEN with `no_rank_competitor`; it proves candidate projection
selection without an exact-link shortcut, not a trained suggestion claim.

The 100k invocation currently performs a read-only preflight. On 2026-12-28 it
recorded 1,511,989,248 free Docker bytes and a conservative 652,800,000,000-byte
requirement from the measured smoke schema, so readiness is false. No 100k
container, schema, cache namespace, migration, seed, profiler or provider call
was started.

After Live-UAT approval, direct host-only regression coverage was added for the
four observed smoke contracts and the 100k non-provisioning capacity gate. It
checks resolver and repository values rather than browser interaction or
snapshots, and does not alter the bounded measurement evidence above.

## Phase C small-NAS-pilot proposal, not authorization

This is a later decision handoff only. It does not start, schedule, automate,
or approve a pilot. A Phase C owner must obtain explicit new approval before
any action and must record every approved bound below. This proposal never
authorizes a large NAS scan or a mutation of existing Dev/UAT/production data.

### Required approval record

Before a pilot, record a named platform and a deliberately limited selection,
such as an explicit fixture-like folder list and maximum ROM/file count. Confirm
the selected NAS mount is immutable or read-only from the scan process and that
the pilot has no write, rename, delete, metadata-update, media-refresh, cache,
catalog, learning-event, or provider-call permission. Stop if a required mount
or permission check cannot prove those bounds.

Freeze and log these inputs before the first read:

- pilot approval ID, owner, UTC window, named platform, selection manifest and
  maximum scan/file/byte/runtime/concurrency budget;
- baseline profile identity and the final Phase 89 revision, fixture version,
  resolver/cache limits, hardware and resource envelope;
- provider policy, frozen provider response set, candidate cap, cache/storage
  namespaces, and confirmation that no persistent dataset is selected;
- separate, independently confirmed training cases and held-out test cases,
  each with privacy-safe provenance and no overlapping source identity, family,
  or confirmation event; and
- outcome-log location, responsible reviewer, read-only mount evidence, and
  the rollback route for the disposable harness and any pilot-local state.

### Stop, rollback, and outcome rules

Stop immediately on any attempted persistent write, provider request, non-read-
only mount, selection outside the recorded manifest, resource budget breach,
incoherent authority token, unexpected OPEN reason, learned direct assignment,
privacy-sensitive output, or evidence leakage between training and held-out
cases. Preserve only bounded, value-free diagnostics required for the outcome
log. Do not enlarge the selection to explain a result.

The rollback route must first stop the isolated pilot process, revoke its
disposable credentials and namespace access, retain the immutable source
selection unchanged, and remove only pilot-owned disposable outputs through the
harness owner procedure. It must never clean, reset, or alter the NAS or an
existing Dev/UAT/production dataset.

For every outcome, log the approved bounds, actual counts, source-selection
digest, revisions, authority tokens, cache/query/resource metrics, OPEN reasons,
provider-policy status, training/held-out separation checks, and a completed,
stopped, or rolled-back result. A successful small pilot is evidence only for
its recorded platform and selection. It cannot turn Phase 88 synthetic values
into real-service evidence or authorize a broader NAS scan.
