# Phase 72 Research: Learning consumption in quick scan and identification

## Decision

Integrate the existing `metadata_learning` subsystem into the one scan
lifecycle. The scan consults a new local decision service before the current
provider fallback. It can reuse an exact, platform-scoped link only when the
provider-qualified target can still be resolved as evidence. For an unseen
variant it retrieves a small, indexed set of active, platform-local learning
candidates, evaluates it with the existing deterministic ranker and hard
guards, and returns `suggestion` or `open`. A suggestion may be supplied as a
provider-search hint inside the existing provider path, but is never a label,
an automatic assignment, or a foreign-media trigger. Failure of learning or
its index is fail-open to the unchanged provider fallback.

This is not a title alias table. The learned ranker is retained as the only
generalization mechanism, uses only successful conscious confirmation and
explicit replacement evidence, and reports ordering values as ranks rather
than probabilities.

## Current implementation findings

- `MetadataLearningRepository` owns all persisted evidence and derived state.
  `record_confirmation`, `retract_context` and `retract_link` already rebuild
  the active exact links and local ranker deterministically. Its labels are
  only confirmed manual choices and an explicit replacement's prior target.
- `original_source_context()` is the canonical raw filename selection used by
  the manual persistence, the manual search API and explicit unmatch. The
  normalised value is only a bounded lookup key. The phase must retain that
  split and must not use an operator's provider search text as training input.
- The ranker already returns `open` for a missing/one-class model and every
  sequel, edition, serial, region or language conflict. It also has a
  lexically dominating-alternative guard. These decisions must be shared by
  scan consumption, not copied into a new heuristic.
- `endpoints/search.py` currently consumes learning only after provider
  candidates are fetched for the manual dialog. `scan_rom()` in
  `scan_metadata_pipeline.py` currently starts hash and provider work without
  consulting the learner. Provider orchestration is split between
  `scan_metadata_primary_providers.py`, `scan_metadata_secondary_providers.py`,
  `scan_metadata_application.py`, and `scan_metadata_finalize.py`.
- The provider result application owns provider-specific IDs and media. Its
  existing preservation and provider-media inventory code must remain the only
  media publisher. Learning must not invent media URLs, republish suppressed
  media or cause a completed game's media sweep.
- Existing link lookup is indexed for exact `(platform_id, source_context)`
  access, but the active-event query is not an adequate 100,000-entry
  candidate-retrieval strategy. Similar lookup needs a derived, platform-bound
  token/index projection with a hard candidate limit and deterministic order.

## Architecture and contracts

### Candidate evidence

Create a derived scan-candidate projection from active manual events. Each row
is provider-qualified and retains its source event, platform, canonical source
context, target provider/id, provider-backed display title and extracted search
tokens. A provider/id is never compared across providers merely because the
numeric value is equal. Rebuild this projection in the same transaction as
active links and ranker coefficients; retraction deletes every projection row
for the affected evidence. The projection is an index, not new training truth.

The existing manual confirmation currently persists an empty candidate snapshot
and derives positive features from `rom.name`. The implementation must extend
the completed manual mutation only to preserve the provider-qualified selected
candidate title or fetched provider result that justified the already-successful
manual choice. It must not backfill historical ROM IDs, infer automatic
assignments, or transform arbitrary unselected provider results into negatives.

### Scan decision levels

`exact` means a current platform/source-context exact link, a selected enabled
provider and an ID/detail resolution whose returned provider identity agrees
with the provider-qualified link. It may enter the usual metadata application
path. `suggestion` means a bounded, independently supported local candidate
that passes all hard guards and has sufficient separation from alternatives.
It may improve the existing provider query, but must leave the normal fallback
and its provider evidence checks in control. `open` means no action by the
learner. No level is a calibrated percentage.

Explicit manual IDs stay protected. Existing IDs whose origin is unknown and
automatic matches are never labels. A scan result never calls confirmation or
adds/replaces/retracts evidence. Repeated scans and concurrent confirmation or
unmatch must observe a coherent decision snapshot or fail open; no per-ROM
model rebuild may be scheduled.

### Scale and invalidation

The rebuild remains event-driven after manual confirmation/retraction. A scan
reads current materialized model/index state, performs indexed retrieval first,
then scores at most a fixed documented candidate cap. It caches only a versioned
derived decision and invalidates it whenever the rebuild advances its version.
No all-against-all comparison, background full-library reclassification or
training against durable Dev/production data is permitted.

### UAT and validation boundary

Before human UAT the executor may run only scoped lint, Python compilation,
frontend typecheck/build when contracts change, static migration inspection and
isolated local demonstrations/measurements. It must not add or run tests,
browser automation, a suite, or live external-provider requests. A disposable
UAT stack, if needed, uses an independent database, Valkey/network/volumes and
fixture media under the actual job directory's `tmp`; it is registered only at
`/home/d1sk/ki-run/data/jobs/za/261211-d13c/tmp/ki-uat-keep.txt` after checking
the real `ki.dockertrack.read_uat_keep` and cleanup dry run. No resolved secret
values belong in evidence or planning artifacts.

## Plan traceability

| Requirement | Plans | Evidence of delivery |
|---|---|---|
| LEARN-EXACT platform/source reuse | 01, 02, 03 | Derived exact link, provider-qualified validation and scanner invocation |
| LEARN-GENERALIZE conservative unseen variants | 01, 02, 03 | Indexed candidates, common ranker and guarded provider hint |
| LEARN-GUARDS identifiers and conflicting context | 02, 03 | Shared hard guards, ID/provider validation and protected mutation boundary |
| LEARN-SCALE bounded 100k operation | 01, 02, 04 | Indexed projection, cap/version cache and synthetic measurement |
| LEARN-MEDIA provider ownership and quotas | 03, 05 | Existing provider-media path preserved and UAT observations |
| LEARN-UAT isolated end-to-end acceptance | 04, 05 | Disposable fixture environment, retention record and human procedure |
| LEARN-DOCS maintainable architecture | 04, 05 | Architecture docs, operational notes and verification report |

## Rejected approaches

- A regular-expression normalizer or global alias map cannot preserve sequence,
  edition, serial and provider boundaries and therefore does not satisfy the
  learning goal.
- Training from existing IDs or scan outcomes would create untraceable,
  self-reinforcing evidence and is prohibited.
- Fetching parallel provider candidate sets just for learning would duplicate
  the scan path, add external traffic and bypass provider ownership. The phase
  instead passes its decision through the existing provider flow.
- Rebuilding an in-memory model for each scan file cannot satisfy the 100,000
  entry latency constraint.

## Delivery constraints

- New runtime modules remain focused and under the repository's 500 logical
  line target. Keep decision policy, repository projection and scan/provider
  adaptation separate.
- Documentation must explain the current scan decision and ownership contract,
  not merely reference this phase.
- Post-UAT tests are explicitly deferred. UAT findings and later test work use
  `gsd-quick`, not a rewrite of this plan set.
