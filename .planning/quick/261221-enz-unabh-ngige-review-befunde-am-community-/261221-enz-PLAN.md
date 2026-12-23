---
quick_task: 261221-enz-unabh-ngige-review-befunde-am-community-
status: planned
branch: ki/za-261221-5ec6
phase_context: 81-za-community-metadata-catalog-technisches-fundament
autonomous: false
files_expected:
  - backend/handler/database/metadata_catalog_handler.py
  - backend/handler/metadata_catalog/resolution.py
  - backend/endpoints/responses/rom_detail.py
  - backend/endpoints/responses/metadata_catalog.py
  - backend/endpoints/metadata_catalog.py
  - frontend/src/__generated__/models/CatalogGenerationResponse.ts
  - frontend/src/v2/components/Settings/MetadataCatalogGenerations.vue
  - frontend/src/locales/*/settings.json
  - docs/BACKEND_ARCHITECTURE.md
  - docs/FRONTEND_ARCHITECTURE.md
  - docs/METADATA_CATALOG.md
---

# Independent review findings, Community Metadata Catalog

## Objective

Close the three blocking Phase 81 review findings without creating a parallel
metadata resolver or changing catalog, provider, ROM, component, or source-file
ownership. Make catalog resolution observable on a real ROM detail read, make
draft selection stable for the same namespace and exact local target, and expose
generation provenance before an administrator activates it.

## Constraints

- Preserve the Phase 81 contract: local explicit values, then catalog, then
  provider, then existing derivation; locale order is local/catalog/provider
  exact/base followed by the documented English fallback. Do not copy catalog
  data into local manual or provider columns.
- A link remains one exact existing ROM or one exact existing component. No
  title matching, catalog-driven inventory creation, provider request, or scan
  side effect is permitted.
- A curation draft identity is stable for the same `(namespace, rom_id)` or
  `(namespace, component_id)` selection. Different namespaces and different
  targets remain separate.
- `CatalogGenerationResponse` remains bounded and path-free. It must expose
  the related release's `namespace`, `trust_level`, and `source_label`, not raw
  package data, keys, paths, or provider payloads.
- Do not add or run tests, Storybook, browser automation, migrations, or test
  suites before the live browser acceptance. Allowed pre-UAT evidence is only
  focused formatting/lint, production-source typecheck/build, generated-contract
  materialization, AST/compile, and `git diff --check` where applicable.

## Task 1: Resolve catalog values on the actual ROM detail read path

**Files:**
`backend/handler/database/metadata_catalog_handler.py`,
`backend/handler/metadata_catalog/resolution.py`,
`backend/endpoints/responses/rom_detail.py`, and the smallest applicable ROM
response contract module.

**Action:**

1. Add one focused read-side handler projection that follows the accepted local
   ROM link to the active generation in the same namespace, finds the linked
   active `CatalogEntry` and its `CatalogLocalizedText`, and returns only the
   catalog scalar/text inputs and release/entry revision needed by the existing
   resolver. Treat absent, rejected, inactive, stale, or tombstoned links as no
   catalog input. Do not duplicate locale matching or scalar-priority logic in
   the database handler.
2. Call the existing `resolve_value()` and `resolve_description()` from this
   projection at the canonical `DetailedRomSchema.from_orm_with_request()` ROM
   detail response path, which is used by `GET /api/roms/{id}` and the existing
   detail-producing endpoints. Keep normal response fields compatible and add
   a typed, bounded resolved-metadata/provenance response projection that makes
   the effective value or text, source, `requested_locale`, `resolved_locale`,
   catalog namespace/identity, and catalog revision observable. Obtain the
   requested locale through the established metadata-locale policy, never by a
   new ad-hoc locale parser. Include only fields that can be resolved from the
   established local/catalog/provider inputs, with no provider I/O.
3. Use the response projection as the single source for the detail consumer;
   do not add a competing frontend resolver. Preserve existing manual clear
   semantics so a cleared private text permits catalog/provider fallback.
4. Add concise domain comments/docstrings at the projection boundary explaining
   the read-only link/generation fence and the resolver priority invariant.

**Done:** A linked, active catalog entry reaches a real ROM detail response;
the response identifies whether the resolved content came from local, catalog,
provider, or none, and reports the requested and resolved language plus catalog
revision when catalog supplied it. An absent or non-accepted link leaves the
existing lower-priority result intact.

## Task 2: Reuse curation drafts and expose generation release provenance

**Files:**
`backend/handler/database/metadata_catalog_handler.py`,
`backend/endpoints/responses/metadata_catalog.py`,
`backend/endpoints/metadata_catalog.py`,
`frontend/src/__generated__/models/CatalogGenerationResponse.ts`,
`frontend/src/v2/components/Settings/MetadataCatalogGenerations.vue`, and all
affected `frontend/src/locales/*/settings.json` files.

**Action:**

1. Make `create_draft()` idempotent. After validating exactly one existing
   target, query an existing draft for the same namespace and exactly that ROM
   or component target before generating a UUID. Return that draft unchanged,
   including its established catalog identity, fields, status, and provenance.
   Only create a UUID when no matching draft exists. Keep the exact-one-target
   validation and make the ORM query unambiguous for null target columns.
2. Extend `CatalogGenerationResponse` with `namespace`, `trust_level`, and
   `source_label`; have `_generation_response()` load/receive the associated
   `CatalogRelease` and populate all three fields for list, stage, activate,
   and rollback responses. Keep the endpoint handler thin and do not return
   release internals beyond these visible provenance fields.
3. Regenerate the frontend OpenAPI output through the repository's established
   schema-only workflow, rather than hand-maintaining generated type semantics.
   Update the settings component to type against the generated response and
   visibly render localized labels for namespace, source label, and local versus
   official trust before its activate action. Add any new strings to every locale
   with real translations, preserve existing v2 primitives/layout/accessibility,
   and do not add a separate UI state resolver.

**Done:** Repeating the same draft request returns the same draft ID and
`catalog_id`; changing namespace or ROM/component target does not reuse it.
Every generation shown in Metadata Sources displays its namespace, source
label, and trust level before activation, and the backend contract and generated
frontend type contain the same three fields.

## Task 3: Keep architecture current and perform the required live check

**Files:** `docs/BACKEND_ARCHITECTURE.md`, `docs/FRONTEND_ARCHITECTURE.md`,
`docs/METADATA_CATALOG.md`, and
`.planning/quick/261221-enz-unabh-ngige-review-befunde-am-community-/261221-enz-SUMMARY.md`.

**Action:**

1. Update the architecture and catalog boundary documentation to name the
   canonical ROM-detail resolution projection, the active-generation/link fence,
   its provenance and locale result, draft idempotency key, and the bounded
   generation trust/source/namespace display contract. Document that this is a
   read-only enrichment and that catalog absence cannot erase local/provider
   values.
2. Before live UAT, run only the allowed static checks appropriate to changed
   production and generated files. Do not create tests or invoke any test suite.
   Inspect the intended diff and `git diff --check` before committing.
3. Using the existing approved ZA Dev stack and the fictional Phase 81 fixture,
   manually operate the corrected browser paths after the implementation: open
   Metadata Sources, stage/list a local generation, verify namespace, source
   label, and local trust before activation, activate it, open the linked ROM
   detail, and confirm catalog-origin text plus the resolved language/revision.
   Also confirm a private German description still wins. Record the exact route,
   fixture identities, observed result, and any blocker in SUMMARY.md. This is
   live browser acceptance, not browser automation.
4. Commit the reviewed code, generated contract, locale, documentation, and
   quick artifacts together on `ki/za-261221-5ec6` with a concise German commit
   message. Do not push, merge, deploy, restart services, or touch real catalog
   data.

**Done:** The documentation describes the implemented ownership and visible
provenance boundaries, the browser has been manually operated through both
generation activation and the ROM detail resolution path, and SUMMARY.md holds
the static and live evidence. No test was created or test suite run before that
live acceptance.

## Acceptance checklist

- [ ] `resolve_value()` and `resolve_description()` are called by the real ROM
      detail serialization path through one catalog-aware projection.
- [ ] The ROM detail response exposes resolved source, requested/resolved locale,
      and catalog identity/revision without exposing raw catalog/package data.
- [ ] The same curation request for one namespace and one exact target retains
      its draft identity; a different namespace or target does not.
- [ ] Generation list/stage/activate/rollback responses expose namespace,
      trust level, and source label; the v2 admin surface displays them before
      activation.
- [ ] Architecture and catalog documentation match the finished data flow.
- [ ] No tests or test suites run before the recorded manual browser acceptance.
