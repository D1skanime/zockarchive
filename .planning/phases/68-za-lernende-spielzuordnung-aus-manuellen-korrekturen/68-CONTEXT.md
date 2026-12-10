# Phase 68: ZA: Lernende Spielzuordnung aus manuellen Korrekturen - Context

**Gathered:** 2026-12-10
**Status:** Ready for planning
**ki-run job:** `261210-1714`
**Phase binding:** `.planning/ki-run/261210-1714.json` binds this job to
`.planning/phases/68-za-lernende-spielzuordnung-aus-manuellen-korrekturen`.

<domain>
## Phase Boundary

ZA records only successful, conscious metadata match, replacement, rejection, and
unmatch actions as provenance-backed learning events. It reuses confirmed source
context deterministically and locally ranks bounded candidate sets for similar,
previously unseen names. The same learner is used by existing scan and manual-match
paths, with safe assignment, suggestion, and open outcomes. Operators can inspect,
correct, or revoke learned connections. Existing provider mappings, explicit manual
choices, source data, provider limits, and existing fallback search remain protected.
</domain>

<decisions>
## Implementation Decisions

### Learning evidence and provenance
- Persist only completed intentional actions. Failed requests, historical IDs, automatic
  matches, and merely existing library entries are not labels.
- Preserve original source name and source-directory context before provider metadata
  can overwrite display fields, together with platform, verified IDs, candidate
  snapshot, chosen provider-qualified target, known rejected previous target,
  extracted features, actor/origin, and decision/model versions.
- Do not infer historical manual corrections and do not turn all unselected search
  candidates into negative labels.
- Retraction deactivates its learned connection and triggers reproducible local model
  rebuild/unlearning. Conflicts remain visible rather than silently resolved.

### Decision policy
- Scope exact learned connections by platform and source context. Never use a global
  title-to-ID table across platforms or conflate title, edition, ROM, and provider ID.
- Generalize from confirmed variants with a small explainable regularized local ranker,
  not an alias table or fixed heuristic sum. Keep sequel, edition, region/language and
  serial conflicts as hard or strongly negative evidence.
- Bound candidate retrieval through platform, verified identifiers, learned variants,
  and local indexes before scoring. Do not compare every library item on each scan.
- Treat low-evidence generalization as a proposal. Automatic assignment needs measured
  validation evidence, enough independent signals, and separation from alternatives;
  uncalibrated values are safety levels, not claimed probabilities.

### Integration and interaction
- Integrate with the existing manual match route, metadata-ID update route, search
  endpoint, and scan metadata pipeline. Do not create a parallel provider search.
- Show compact German explanations in the existing match workflow, such as matching
  platform, confirmed similar spelling, and conflicting sequel number.
- Add a compact operator settings view for learned links, their source evidence, and
  correction/retraction. Reuse v2 primitives, tokens, permission patterns and locale
  conventions.
- The learner must fail open to existing search/fallback behavior, be idempotent under
  concurrent scan/correction requests, and honor current authorization/actor rules.

### Scale, evidence, and operational boundary
- Use an incremental or background rebuild, not full re-indexing per action and never
  block UI or scan processing on training. Make model version/state restorable.
- Measure candidate bounds and latency against a disposable synthetic 100,000-entry
  dataset without modifying durable development data or calling providers.
- Demonstrate exact reuse, unseen similar-name improvement, contrast cases, retraction,
  restart persistence, and duplicate-safe scans with stable local candidates.
- Before human UAT, run only lint, typecheck, build, static inspection, and isolated
  synthetic measurements. Do not add or run tests, browser automation, or external
  provider calls. Post-acceptance tests remain explicitly deferred.

### the agent's Discretion
Choose the precise feature representation, local model form, conservative thresholds,
database schema, task scheduling mechanism, and compact settings placement, provided
they satisfy the above safety, explainability, reversibility, and scale constraints.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/endpoints/roms/__init__.py` owns metadata-ID updates and unmatch handling;
  `backend/endpoints/roms/manual_match.py` owns post-persistence manual-match effects.
- `backend/endpoints/search.py` and `backend/handler/metadata/metadata_search.py` own
  existing candidate search and name similarity; `scan_metadata_pipeline.py` owns scan
  orchestration.
- `frontend/src/v2/components/Dialogs/MatchRomDialog.vue` and
  `EditRomDialog.vue` provide the active manual match and unmatch surfaces.
- The v2 component library, `useCan`, `useSnackbar`, generated OpenAPI contract, and
  locale namespaces are the shared frontend integration paths.

### Established Patterns
- Endpoints validate and authorize, handlers own business logic, and SQLAlchemy models
  plus Alembic migrations own durable state.
- Provider-specific IDs are persisted on `Rom`; platform is the primary catalogue
  context. Existing manual match effects run only after persistence succeeds.
- v2 components use reusable primitives, generated backend types, localized text, and
  permission-gated actions.

### Integration Points
- Manual metadata persistence can record a label only after the canonical ROM update
  succeeds. Unmatch must retract known applicable learning without creating a label.
- Scan ranking can obtain bounded local suggestions before provider matching and must
  preserve the current provider fallback when learning has no safe result.
- Search results can carry learning rationale without changing provider lookup or
  causing external requests.
</code_context>

<specifics>
## Specific Ideas

The 2026-12-09 crawler misassignment analysis is the required baseline. Its
log-odds sketch is a starting point, not a prescribed or calibrated model. The
first deliverable must already generalize from confirmed corrections to genuinely
similar unseen cases, while remaining conservative.
</specifics>

<deferred>
## Deferred Ideas

- Tests and Storybook coverage for accepted learning behavior are deferred until
  explicit post-UAT authorization.
- A broad migration of every provider matcher to RapidFuzz is out of scope.
- Any live-provider or durable-library bulk reclassification is out of scope.
</deferred>
