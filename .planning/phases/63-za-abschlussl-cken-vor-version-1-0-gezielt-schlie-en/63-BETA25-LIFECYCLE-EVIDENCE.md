# Beta25 Lifecycle Evidence

This is candidate-specific pre-release evidence for human review. It does not
approve version 1.0, a release, or a changed image candidate.

## Evidence Boundary

- Runner: `backend/tools/phase63_lifecycle.py`, using the Phase 34 canonical-root,
  generated-environment, ownership-label, internal-network, read-only-fixture,
  and owned-only-cleanup guards.
- Source fixture: `backend/tests/tasks/fixtures/sample_metadata.zip`, 2,597 bytes,
  SHA-256 `5a34b76ce3e9d7c3583525f74878fb4e772923f73d9af944efc007a56df50fb0`.
  The runner copied it into each generated run directory and mounted the copy
  read-only. The repository source file was not modified.
- Retained receipts are redacted. Generated run IDs, network IDs, volume IDs, and
  names that include the generated credentials are replaced with placeholders.
- Each candidate had a distinct generated `pgdp34-*` project, internal network,
  containers, and volumes. After each run, an exact ownership-label query found
  zero remaining containers, volumes, and networks for that run.

## Full Candidate

| Field | Observation |
| --- | --- |
| Beta25 label | `0.1.0-beta.25` |
| Immutable runtime and deployment reference | `ghcr.io/d1skanime/zockarchive@sha256:a6c7147ec03db253c392fbc294598135f5465d4b6014ebe8de32ac57ece2508a` |
| Pulled image architecture | `amd64` |
| Redacted receipt | `63-BETA25-FULL-RECEIPT.json` |
| Cleanup | Passed for this run's ownership label, with no remaining owned resource. |

The isolated exact-image probe was run for both amd64 candidates with a
generated, read-only `lifecycle-fixture.zip`. The app containers started, but
the local `/api/setup/folders` and `/api/setup/library` probes received
connection-refused responses. The receipts record those failed stage attempts.
No setup or library result is therefore claimed as successful.

The exact requested predecessor
`ghcr.io/d1skanime/zockarchive:0.1.0-beta.24` was not locally observable by
the runner (`docker image inspect` returned no such image). The runner does not
pull predecessor tags, so this is a local predecessor-observation limit, not a
claim that the registry lacks that tag. It therefore did not attempt upgrade,
backup, restore, restart/login, or preservation comparison.

No setup, login, library, small-download, upgrade, backup, restore, or
restart/login stage is claimed as passed. The receipt records the failed local
setup/library probes, the unobserved stages, and unavailable preservation
comparison.

## Slim Candidate

| Field | Observation |
| --- | --- |
| Beta25 label | `0.1.0-beta.25-slim` |
| Immutable runtime and deployment reference | `ghcr.io/d1skanime/zockarchive@sha256:ced4f0784cfa297dee689e42408929d66979ce41292ef1520041ef9181e71135` |
| Pulled image architecture | `amd64` |
| Redacted receipt | `63-BETA25-SLIM-RECEIPT.json` |
| Cleanup | Passed for this run's ownership label, with no remaining owned resource. |

The isolated exact-image probe was run for the slim candidate under the same
generated resource guard. Its local setup and library HTTP probes also received
connection-refused responses. No successful application stage is claimed.

The exact requested predecessor
`ghcr.io/d1skanime/zockarchive:0.1.0-beta.24-slim` was not locally observable
by the runner (`docker image inspect` returned no such image). The runner does
not pull predecessor tags, so this is a local predecessor-observation limit,
not a claim that the registry lacks that tag. It therefore did not attempt
upgrade, backup, restore, restart/login, or preservation comparison.

No setup, login, library, small-download, upgrade, backup, restore, or
restart/login stage is claimed as passed. The receipt explicitly records all
unobserved stages and the unavailable preservation comparison.

## Architecture and Lineage Limits

The repository release workflows configure both `linux/amd64` and `linux/arm64`
build platforms for full and slim images. That workflow configuration is build
evidence only. The two pulled local image observations above are `amd64`; no
application lifecycle smoke is claimed because the required predecessor was not
observable. This host has no arm64 runtime capacity, so
`no-arm64-runtime-smoke` applies to both candidates.

Each receipt binds its Beta25 label, immutable runtime reference, observed
architecture, fixture hash, and generated-resource lifecycle. The runner
resolves a reviewed label to the pinned reference before runtime attribution.
An altered registry tag, resolved digest, image bytes, or candidate reference
invalidates every prior receipt and requires fresh evidence. A matching tag
name with a different digest is a different candidate. A backup, if the
missing predecessor path is later observed, is a data rollback point and not a
code rollback claim.

The receipts preserve failed and unavailable observations rather than replacing
them with a pass. The open evidence limits are: exact-image local HTTP
readiness failure, locally unobservable matching predecessor images, no
successful application lifecycle stages, no before/after
catalog/media/identifiers/settings/selections comparison, and no arm64 runtime
smoke.
