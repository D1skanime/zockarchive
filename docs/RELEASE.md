# ZockArchive release operations

This guide records the current Beta25 pre-release evidence for human review. It
does not create a tag, GitHub release, image publication, registry login, push,
merge, or version 1.0 approval.

## Exact image policy

Operators must deploy the reviewed immutable reference, not a mutable tag. The
Beta25 labels remain human-readable candidate names:

```text
0.1.0-beta.25 (full)
0.1.0-beta.25-slim (slim)
```

The release workflow configures `linux/amd64` and `linux/arm64` builds for the
full and slim image targets. This is workflow build configuration, not runtime
smoke evidence for both architectures. It never publishes `latest`, major, or
minor aliases. A mutable convenience tag such as `beta` is not a deployment
approval or replacement for an exact reviewed tag.

For the observed exact candidates, the isolated runner pulled amd64 images and
recorded the following digests:

| Label                     | Immutable runtime and deployment reference                                                              | Pulled architecture |
| ------------------------- | ------------------------------------------------------------------------------------------------------- | ------------------- |
| Full `0.1.0-beta.25`      | `ghcr.io/d1skanime/zockarchive@sha256:a6c7147ec03db253c392fbc294598135f5465d4b6014ebe8de32ac57ece2508a` | `amd64`             |
| Slim `0.1.0-beta.25-slim` | `ghcr.io/d1skanime/zockarchive@sha256:ced4f0784cfa297dee689e42408929d66979ce41292ef1520041ef9181e71135` | `amd64`             |

See the [Beta25 lifecycle evidence](../.planning/phases/63-za-abschlussl-cken-vor-version-1-0-gezielt-schlie-en/63-BETA25-LIFECYCLE-EVIDENCE.md)
and its separate full and slim receipts for the evidence boundary. No arm64
runtime capacity was available, so there is no arm64 application smoke claim.
The lifecycle runner resolves each reviewed label to its pinned reference before
runtime attribution. An altered registry tag, resolved digest, image bytes, or
candidate reference invalidates every associated receipt and requires fresh
evidence. A matching tag name with a different digest is a different candidate.

## Installation, update, and recovery

For installation and stack settings, follow [the Portainer guide](PORTAINER_INSTALL.md).
Keep existing service identities, persistent volumes, host paths, stack
settings, and secrets unless an authorized migration says otherwise. The source
archive follows its separate NAS backup policy and must not be copied into Git
or replaced during an update.

Before an update, take a database-aware backup of the actual project-prefixed
`pgdp_mysql_data`, `pgdp_resources`, and `pgdp_redis_data` volumes, the asset
and configuration paths, and a secure recovery copy of stack settings and
secrets. A backup is a version-compatible data recovery point, not a code
rollback promise. Code rollback is not database rollback. When recovery is
needed, restore a matching backup with a version-compatible procedure.

Deploy one reviewed immutable reference above using the existing storage identities, then have
a human verify health, login, library access, and a small download. A future
upgrade proof must use a locally observable matching predecessor, run setup,
login, library, small-download, upgrade, backup, restore, and restart/login,
then compare catalog, media, identifiers, settings, and selections. The current
Beta25 evidence does not claim any of those lifecycle stages passed: neither
Beta24 predecessor image was locally observable to the runner.

## Credential boundary

Embedded ScreenScraper developer credentials are an accepted known condition of
the source image. Their values are not documented here, must not be copied into
logs, screenshots, issues, or configuration, and this guide neither rotates
nor validates them. Personal provider credentials remain operator-controlled
stack secrets. This accepted limitation is not a release blocker and does not
authorize broader credential, provider, or configuration changes.

## Human release authority

Before any tag, release, image publication, registry action, merge, or push,
the release owner must review the exact-candidate evidence, known limits,
technical checks, and human UAT. Only an explicit human approval can authorize
a release. A successful build, image pull, static review, or this document does
not replace that approval.
