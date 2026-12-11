# Phase 72: ZA: Lernwissen sicher in Schnellscan und Identifikation anwenden - Context

**Gathered:** 2026-12-11
**Status:** Ready for planning
**Mode:** Autonomous, requirements supplied by the human
**ki-run job:** `261211-d13c`
**Phase binding:** `.planning/ki-run/261211-d13c.json` binds this job to
`.planning/phases/72-za-lernwissen-sicher-in-schnellscan-und-identifikation-anwen`.

<domain>
## Phase Boundary

Apply only proven, manually created learning evidence to new quick-scan and
identification decisions. Reuse exact platform/source-context matches safely,
rank genuinely unseen variants conservatively, and leave uncertain outcomes on
the existing provider fallback path. This phase does not retrain from automatic
results or bulk-reassign the existing library.
</domain>

<decisions>
## Implementation Decisions

### Canonical evidence and safety
- The original source context, never a provider-help search term, is the common
  source for confirmation, lookup, scan and revocation.
- Explicit manual IDs are immutable. Existing IDs with unknown provenance and
  automatic matches are not training truth.
- Exact links remain platform and source-context scoped. Sequel, edition,
  serial/product-code, region, language and contradictory IDs are retained as
  hard guards or strong negative signals.
- Retraction/unmatch removes every active effective label only for that ROM
  context, rebuilds deterministically, invalidates cached decisions, and is
  idempotent under concurrent requests.

### Scan decision policy
- Scan integration must invoke the existing learner before normal provider
  fallback, rather than add a parallel search path.
- A proven exact match may be reused. Unseen variants use the existing local
  ranker only after bounded candidate retrieval, independent evidence, a safe
  separation from alternatives, and automated validation. Otherwise outcomes
  are proposal or open, never a fabricated probability.
- A candidate without provider evidence stays open and cannot fetch foreign
  media. Provider identity and media ownership remain provider-specific.

### Operational and media limits
- Candidate retrieval is indexed and platform-bounded before scoring. Work is
  batched/incremental, cache invalidation is safe, and UI/scan work does not
  wait for a per-file model rebuild.
- Existing automatic-media behavior remains intact: new or incomplete games can
  fill only the existing maximum of ten per category; complete games do not
  trigger a media sweep, and deleted/suppressed media is never retried solely
  because learning ran.
- No durable development or production data is trained, changed, or bulk
  reassigned. Scale evidence uses an isolated synthetic measurement only.

### Validation and delivery
- Before human UAT, run lint/typecheck/build and isolated local demonstrations,
  not testsuites, browser automation, or external provider calls.
- Retain an isolated UAT environment only when created, record it at the exact
  job path, and document its address, fixtures, decisions, evidence and limits.

### the agent's Discretion
Choose the storage/index implementation, queue boundary, migration shape and
conservative rank thresholds while preserving the above contracts.
</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Learning contract
- `docs/analysis/crawler-metadata-misassignment-analysis-2026-12-09.md` - baseline evidence, current matcher paths and safety concerns.
- `.planning/phases/69-za-lernende-spielzuordnung-aus-manuellen-korrekturen/69-CONTEXT.md` - established learning lifecycle and provenance contract.
- `.planning/phases/69-za-lernende-spielzuordnung-aus-manuellen-korrekturen/69-VERIFICATION.md` - accepted pre-UAT verification boundary.

### Product architecture
- `docs/BACKEND_ARCHITECTURE.md` - scan, metadata and persistence ownership.
- `.planning/ROADMAP.md` - Phase 72 scope and boundary.
</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/models/metadata_learning.py` and `backend/handler/metadata/learning/` own persisted evidence, features, ranking and mutation boundaries.
- `backend/handler/scan_metadata_pipeline.py`, `backend/handler/scan_metadata_finalize.py` and metadata handlers own the existing quick-scan/provider flow.

### Established Patterns
- Endpoints authorize and validate, handlers own lifecycle decisions, and migrations own durable schema changes.
- Provider fallbacks remain the source of provider evidence and media ownership.

### Integration Points
- The scanner must consume learner decisions before its provider fallback and mutation paths must invalidate effective learned decisions after retraction.
</code_context>

<specifics>
## Specific Ideas

The Dibalo.3.ripper.of.soul family is the representative spelling/typo case.
It must not collapse into Diablo II or a base game merely because the title is
similar. Held-out variants must demonstrate the learning gain without leaking
training labels.
</specifics>

<deferred>
## Deferred Ideas

- Post-acceptance logic, integration and regression tests.
- Broader provider matcher replacement or a global alias table.
</deferred>
