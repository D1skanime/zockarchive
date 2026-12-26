---
quick_id: 261226-j2q
job_id: 261226-6373
status: planned
phase: 86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden
type: execute
wave: 1
depends_on: []
files_modified:
  - backend/handler/metadata_catalog/community_evidence_projection.py
  - backend/handler/metadata/learning/features.py
  - backend/handler/scan_metadata_context.py
  - backend/handler/scan_metadata_result.py
  - backend/endpoints/sockets/scan_rom_identification_media.py
  - backend/endpoints/responses/scan_operations.py
  - backend/handler/scan_inventory_status.py
  - backend/handler/scan_operation_projection.py
autonomous: true
requirements: [LRN-01, LRN-02, GB-01, META-01, CAT-01, MEDIA-01]
must_haves:
  truths:
    - "A structured Community original_context can nominate a Game Boy provider target only when title and all present protected signals agree with the scan source."
    - "Missing, contradictory, ambiguous, revoked, unsupported, or unparsable evidence remains an attributable OPEN outcome."
    - "Public scan-operation items expose bounded Community attribution and actual existing media-publication outcome per title, including completed attempts."
  artifacts:
    - path: backend/handler/metadata_catalog/community_evidence_projection.py
      provides: "Fail-open structured scan-context comparison."
    - path: backend/endpoints/responses/scan_operations.py
      provides: "Data-minimized public attribution and media-outcome response contracts."
    - path: backend/handler/scan_operation_projection.py
      provides: "Attempt-scoped operation result projection."
  key_links:
    - from: backend/handler/scan_metadata_context.py
      to: backend/handler/metadata_catalog/community_evidence_projection.py
      via: "shared protected scan-context normalization"
      pattern: "get_active_community_exact_reference"
    - from: backend/endpoints/sockets/scan_rom_identification_media.py
      to: backend/handler/scan_metadata_result.py
      via: "existing per-ROM media-publication result into the matching checkpoint"
      pattern: "publish_identified_rom_media|record_provider_result"
    - from: backend/handler/scan_inventory_status.py
      to: backend/endpoints/responses/scan_operations.py
      via: "safe nested operation-item projection"
      pattern: "decision_attribution|media_outcome"
---

# Phase 86 quality gate: Community context and operation evidence

## Objective

Close only the two failed Phase-86 verifier truths: compare package-shaped
structured `original_context` with compatible protected scan facts, and expose
bounded Community attribution plus the actual existing media-publication
outcome in normal operation items. Preserve the existing catalog, provider,
checkpoint, and owned-media lifecycle.

## Read first

- `.planning/phases/86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden/86-CONTEXT.md`
- `.planning/phases/86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden/86-RESEARCH.md`
- `.planning/phases/86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden/86-03-PLAN.md`
- `.planning/phases/86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden/86-03-SUMMARY.md`
- `.planning/phases/86-za-anbieter-ids-aus-community-paket-im-schnellscan-verwenden/86-VERIFICATION.md`
- `backend/handler/metadata_catalog/community_evidence_projection.py`
- `backend/handler/metadata/learning/features.py`
- `backend/handler/scan_metadata_context.py`
- `backend/handler/scan_metadata_result.py`
- `backend/endpoints/sockets/scan_rom_identification_media.py`
- `backend/endpoints/responses/scan_operations.py`
- `backend/handler/scan_inventory_status.py`
- `backend/handler/scan_operation_projection.py`

## Scope and constraints

- This is a narrow quality-gate correction, not a new provider integration,
  search path, media pipeline, migration, package regeneration, or direct
  ROM/catalog assignment.
- Personal exact links and exact-hash authority stay ahead of Community
  evidence. Community evidence can only nominate the existing exact provider
  fetch, whose response validation remains the only bridge to metadata,
  catalog-link, and owned-media work.
- Do not infer success from a filename, title, hash coincidence, old file, or
  old media record. Never expose raw package rows, source contexts, NAS paths,
  URLs, credentials, exception text, or environment values.
- Do not add or run tests, start a browser, provider, Docker, Portainer, DB,
  NAS, runtime, or UAT workflow. Use focused static compilation, targeted lint,
  `git diff --check`, and source/diff inspection only.
- Existing architecture documentation already describes the single Community,
  provider-validation, and media-owner contract. Amend it only if the final
  public operation-result contract otherwise makes a current statement false.

## Tasks

### Task 1: Compare structured Community context against protected scan facts

**Files:**

- Modify: `backend/handler/metadata_catalog/community_evidence_projection.py`
- Modify: `backend/handler/metadata/learning/features.py`
- Modify: `backend/handler/scan_metadata_context.py`

**Action:** Replace raw `fs_name` versus serialized-object equality with one
shared, conservative scan-context normalization boundary. Derive bounded title,
region, language, serial, edition, and sequel facts from the scan source while
retaining original source text for existing learning behavior. Compare imported
`original_context` field-by-field, not by concatenating it and requiring a
literal filename match. Title can use normal case, whitespace, and ordinary
filename-decoration normalization. Every protected signal present on either
side must agree. Do not discard, translate, fill, or guess a protected signal.

Retain active-generation, validity, retraction, provider-namespace,
identity-link, unique-target, snapshot-token, personal-precedence, and
provider-response guards. Return a stable OPEN reason if the source cannot be
safely parsed or fields are incomplete, missing, contradictory, or ambiguous.
Do not change provider enablement, fallback/search order, package schema, or
create a title-only match path.

**Done:** Supplied structured Game Boy context reaches the existing exact
candidate path only with full protected-signal agreement, and mismatches remain
fail-open and attributable.

### Task 2: Project attribution and real media outcome into operation items

**Files:**

- Modify: `backend/handler/scan_metadata_result.py`
- Modify: `backend/endpoints/sockets/scan_rom_identification_media.py`
- Modify: `backend/endpoints/responses/scan_operations.py`
- Modify: `backend/handler/scan_inventory_status.py`
- Modify: `backend/handler/scan_operation_projection.py`
- Modify only if accuracy requires it: `docs/BACKEND_ARCHITECTURE.md`

**Action:** Extend the transient attribution/checkpoint flow with the real,
bounded outcome emitted by the owned per-ROM media-publication path. Keep it
attempt-scoped and associate it only with the matching ROM, mapping, revision,
and relative path. Define strict, URL-free response models and project through
`item_facts()` into `ScanOperationItemResult`: decision origin, selected
provider-qualified target only when selected, stable open/failure reason,
existing provider observation summary, and actual media outcome code(s) or an
explicit not-attempted state. Preserve all current response bounds.

Expose these facts in normal item pages and completed-attempt views, not merely
as an internal Community visibility predicate. Provider and media outcomes stay
distinct: a 403 or other provider failure stays a failure, and old/present
media cannot become an adopted-ID success. Do not add a table, migration,
endpoint, provider call, retry loop, raw checkpoint output, or parallel media
or reporting path.

**Done:** Isolated UAT can read a safe item result per relevant title with
Community origin and selected target, actual provider result, media-publication
outcome, and open/failure reason across completed attempts.

### Task 3: Record static evidence and handoff

**Files:**

- Create: `.planning/quick/261226-j2q-phase-86-verifikationsl-cken-community-k/SUMMARY.md`
- Modify only if Task 2 proves it inaccurate: `docs/BACKEND_ARCHITECTURE.md`

**Action:** Inspect the final diff to confirm no change to catalog activation,
personal learning, hash precedence, provider adapters, retries, direct
assignment, media ownership, schema, or runtime configuration. State in the
Summary whether architecture wording remained accurate or identify the precise
updated paragraph. Record static evidence and deferred human UAT only, without
package contents or resolved configuration values.

**Verify:**

`cd backend && PYTHONPYCACHEPREFIX="$TMPDIR/za-261226-j2q-pycache" uv run python -m compileall handler/metadata_catalog/community_evidence_projection.py handler/metadata/learning/features.py handler/scan_metadata_context.py handler/scan_metadata_result.py endpoints/sockets/scan_rom_identification_media.py handler/scan_inventory_status.py handler/scan_operation_projection.py endpoints/responses/scan_operations.py`

`trunk check backend/handler/metadata_catalog/community_evidence_projection.py backend/handler/metadata/learning/features.py backend/handler/scan_metadata_context.py backend/handler/scan_metadata_result.py backend/endpoints/sockets/scan_rom_identification_media.py backend/handler/scan_inventory_status.py backend/handler/scan_operation_projection.py backend/endpoints/responses/scan_operations.py docs/BACKEND_ARCHITECTURE.md`

`git diff --check`

**Done:** Focused static checks and whitespace validation pass, and the Summary
records the exact scope with no prohibited runtime/test/UAT activity.

## Acceptance criteria

- Structured Community `original_context` is compared as protected identity
  facts compatible with scan-context format, never as raw filename equality or
  a title-only search.
- Unknown or conflicting protected signals remain attributable OPEN results;
  Community evidence never outranks personal/exact-hash authority or provider
  validation.
- The existing operation result exposes bounded Community attribution and real
  media outcome per title, including completed attempts.
- No test, browser, UAT harness, provider request, Docker/Portainer, DB, NAS,
  package regeneration, migration, or runtime action occurs.

## Summary output

Create `.planning/quick/261226-j2q-phase-86-verifikationsl-cken-community-k/SUMMARY.md`
after execution with status, changed files, static commands/outcomes,
documentation disposition, and deferred human UAT only.
