# Phase 87: ZA Official community packages publisher approval and verification - Context

**Gathered:** 2026-12-26
**Status:** Ready for planning
**Mode:** Autonomous continuation of the human-approved job
**Job:** `261226-da48`

<domain>
## Phase Boundary

Extend the existing local community-catalog workflow with a clear publisher-only
official-release path. A curator exports only reviewed fields, signs the exact
manifest outside ZockArchive with the owner-held Ed25519 private key, and makes
the manifest, signature, and named shards available to recipients. Recipient
installations independently configure trusted public verification material and
can import, inspect, activate, and roll back an official generation through the
normal protected UI.

Local packages and local customization remain supported but cannot replace an
official generation in the same namespace or appear official. This phase does
not create a public submission or distribution service, ship a private key, or
change the pre-existing local curation semantics.
</domain>

<decisions>
## Implementation Decisions

### Publisher authority and curation
- Official status is determined exclusively by successful verification with the
  independently configured publisher public key. The private key stays outside
  the application, environment, repository, logs, packages, and assets.
- Reuse the current curation draft, per-field rights confirmation, export,
  schema-2 validation, staging, activation, and rollback flow. Export remains
  local until an external signing step is performed.
- Examine and enforce existing administrator and curation gates so an owner can
  limit publisher curation to their own account without any hard-coded user ID.
  A local administrator cannot assert official trust.

### Import trust boundary
- Reuse the current Ed25519 library and verification function. Verify the exact
  received manifest bytes before staging, then validate every supplied shard
  against the authenticated manifest.
- Official uploads require a signature and configured trusted public key. A
  missing, malformed, changed, or wrong-key signature is rejected before
  activation with a clear bounded error and never falls back to local.
- Local packages stay visibly local. They cannot replace or impersonate an
  official namespace generation. Any failed import leaves the active valid
  generation untouched.

### Operator experience and evidence
- Extend the protected metadata-source UI with an explicit local versus official
  choice, required official signature input, and visible trust source and result.
  Preserve the existing activation and rollback affordances.
- Keep backend OpenAPI as the source of truth and regenerate generated frontend
  types for any contract change. Use existing v2 primitives, permissions,
  localized strings, form/loading, and snackbar patterns.
- Document the publisher signing workflow and a private, reproducible recipient
  installation using harmless fixtures and a separate test key. Root performs
  final browser UAT. Before UAT, run typecheck/lint/build only, not tests.

### the agent's Discretion
- The exact request DTO and presentation wording may be chosen to fit existing
  contracts, provided trust cannot be asserted by client input alone.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `handler.metadata_catalog.package` validates bounded schema-2 manifests and
  exact named JSONL shards, including per-shard digest and size.
- `handler.metadata_catalog.trust.verify_ed25519_signature` verifies exact
  manifest bytes with `cryptography` and a deployment-configured public key.
- `handler.metadata_catalog.importer.stage_package` already stages verified
  local or official generations without changing an active predecessor.
- `MetadataCatalogGenerations.vue` is the protected v2 generation/import UI.

### Established Patterns
- Metadata catalog import is a bounded owned-storage RQ job. Activation and
  rollback are separate protected actions.
- `METADATA_CATALOG_CURATION_ENABLED` gates developer curation; public trust
  configuration belongs to runtime deployment, not repository environment files.

### Integration Points
- `backend/endpoints/metadata_catalog.py` owns protected package, generation,
  curation, activation, and rollback endpoints.
- Generated frontend API types derive from backend response and request models.
- `docs/METADATA_CATALOG.md` is the operator and trust-boundary reference.
</code_context>

<specifics>
## Specific Ideas

- UAT covers a valid signed import and activation, modified shard, modified
  manifest, wrong signer, local package, and authorization at real endpoints.
- The second recipient installation is private, has separate database, media,
  cache, URL, and harmless fixture data. No production data or keys are used.
</specifics>

<deferred>
## Deferred Ideas

- Public submission, publication hosting, key rotation service, production key
  generation, and external community moderation are outside this phase.
</deferred>
