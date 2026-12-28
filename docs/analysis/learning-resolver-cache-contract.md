# Learning resolver cache contract

## Scope and bounds

The learning scan resolver owns two process-local caches. They reduce repeated
work only after the resolver has obtained both local and Community authority
observations. They are not a shared cache, an authority store, or a substitute
for provider detection.

The Phase 89 isolated profile reserves a combined process-cache budget of
200,000 entries and 256 MiB. The resolver divides that budget equally:

| Cache          | Entry bound | Accounted-byte bound |
| -------------- | ----------: | -------------------: |
| Decisions      |     100,000 |              128 MiB |
| Query variants |     100,000 |              128 MiB |

The byte value is a conservative process-local estimate of the cached key and
value object graph. An entry whose estimate exceeds its cache budget is not
retained. The cache removes least-recently-used entries before retaining a new
entry, so eviction is deterministic for a given request sequence. A process
restart begins with no entries and all lifecycle counters at zero.

## Authority identity and use

Neither cache is consulted until the resolver has read the local state before
and after its candidate and Community projection reads, and has read a stable
Community snapshot a second time. The decision and query-variant keys include:

1. platform ID;
2. normalized source context;
3. local derived-state version;
4. local model version;
5. every active catalog generation and Community projection version; and
6. every Community validity boundary, including exact-reference projection
   tokens.

The query-variant key also contains provider and variant index because its
value is provider-qualified. A cached decision retains provider-qualified
targets only. It never becomes a direct ROM assignment.

An absent, unreadable, or changing local version, model version, Community
generation, projection version, or validity boundary produces the established
OPEN result before either cache is used. A cache accounting or policy failure
is treated as a miss: the resolver does not read a cached value and completes
the already validated uncached path. It does not promote cache state into
authority.

## Invalidation matrix

| Authority transition                       | Cache effect                                                          | Resolver result                                                     |
| ------------------------------------------ | --------------------------------------------------------------------- | ------------------------------------------------------------------- |
| Local confirmation or correction           | Derived-state or model token changes, so earlier entries cannot match | Read the new state or OPEN if it changes during the read            |
| Local retraction                           | Derived-state token changes, so earlier entries cannot match          | Read the new state or OPEN if incoherent                            |
| Community retraction or validity expiry    | Projection token or validity boundary changes                         | Re-read Community state or OPEN if it changes during the read       |
| Catalog activation or rollback             | Catalog generation or Community projection token changes              | Re-read Community state or OPEN if it changes during the read       |
| Contradictory local and Community evidence | The merged snapshot excludes contradictory Community evidence         | Use the fresh merged projection, never an entry under the old token |
| Stale, failed, or incomplete evidence      | No complete stable token exists                                       | OPEN, allowing ordinary provider detection                          |
| Process restart or explicit cache reset    | All retained entries are discarded                                    | Fresh token reads before any future cache use                       |

Time-to-live expiry is not an invalidation mechanism. Version identity and the
two-read stability check are the authority boundary.

## Observability and isolated evidence

Each cache reports hit, miss, eviction, reset, policy-failure, current-entry,
current-byte, peak-entry, peak-byte, entry-limit, and byte-limit counters. The
resolver exposes both cache reports through `cache_metrics()` to the Phase 89
isolated runner while retaining the existing length and values inspection seam.
The profile records the `decisions` and `query_variants` objects unchanged,
alongside an explicit telemetry-source label, query count, SQL fingerprints and
plans, latency, throughput, RSS, complete selected-scale volume, reviewed
limits, response/report bounds, safe host/dependency identities, queue counts,
conditionally available queue age, and the open-proof marker. Redis service
and queue observations remain separate and are never substituted for
process-cache telemetry.

The immutable main resolver predates `cache_metrics()`. For that source tree
only, the supplied branch profiler swaps its plain in-process dictionaries for
a bounded compatibility adapter without writing to the selected checkout. Its
reports use the same metric shape but are labeled
`main_compatibility_adapter`, never native bounded-cache instrumentation. Its
counters are synchronized, process-local telemetry: one re-entrant lock covers
the LRU entries, accounting, refresh, eviction, reset, length/values snapshots,
and counters. Branch-after `cache_metrics()` remains native resolver telemetry.
The adapter cannot change the selected resolver checkout or promote cache state
into authority.

No cache evidence is claimed yet. The approved MariaDB/cache harness required
by `docs/analysis/learning-service-profile.md` is unavailable to this job.
Root must run the immutable main-before and branch-after profiles with the
same fixture, ephemeral schema/cache namespace pattern, service image, and
hardware. That handoff must exercise correction, local and Community
retraction, catalog rollback, contradictory state, version change, restart,
and concurrent scans. A scenario that cannot run in the isolated harness
remains explicitly open rather than receiving a synthetic pass claim.

## Isolated comparison status

The retained exact main-before revision is
`44262e34b8caf1276f7f41c1001469d564c5172a`. The branch-after revision for this
cache implementation is `68d4d391a`. No approved disposable MariaDB/cache
harness, service image, or temporary checkout archive was available in this
job, so neither revision has an isolated cache report.

Root must follow the existing Phase 89 service-profile handoff for both
revisions, without switching the shared checkout. The supplied profiler runs
from the branch and imports a separately supplied, revision-validated,
read-only resolver checkout. For each 100k and 500k run, attach the bounded
JSON report containing distinct decision and query-variant cache metrics, query
counts, normalized SQL fingerprints/plans, latency, throughput, RSS, complete
scale volumes, reviewed limits, response/report bounds, and the value-free
safe host/dependency and queue observations. Queue age is an age or `null` with
an availability status, never a fabricated number. Repeat the same fixture with
the authority transitions listed above and record the post-transition result as
either a fresh token-valid decision or OPEN. All four 100k/500k reports and all
Root service/UAT observations remain **OPEN**. Do not interpret the Phase 88
in-process measurements as this missing service proof.
