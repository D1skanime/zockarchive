# Phase 68 Research: Learning from manual metadata corrections

## Existing boundaries

- `backend/endpoints/roms/__init__.py` owns the authorized update and unmatch
  mutation. It invokes `finalize_manual_match` only after persistence, making
  that function the safe label-recording boundary.
- `backend/endpoints/roms/manual_match.py` already isolates post-persistence
  manual-match effects. The learning recorder belongs beside it, not in a UI
  request or provider adapter.
- `backend/endpoints/search.py` obtains and merges the existing provider
  candidates. Learning must rank that returned bounded candidate set and must
  never create a second provider query path.
- `backend/handler/scan_metadata_pipeline.py` coordinates scan matching.
  Learned exact links or conservative suggestions may be consulted before the
  provider fallback, but must never overwrite a protected existing ID.
- `frontend/src/v2/components/Dialogs/MatchRomDialog.vue` is the active
  manual matching surface. `EditRomDialog.vue` invokes the existing unmatch
  mutation. The feature belongs in these components and a small settings view.

## Recommended architecture

Use append-only `metadata_learning_events` plus derived active
`metadata_learning_links` and model-state metadata. An event has a UUID
idempotency key, actor, platform and original source context, selected and
previous provider-qualified targets, bounded candidate snapshot, features,
origin/version and a retraction relation. Unique constraints protect repeated
requests. Retraction deactivates affected links and queues a reproducible
rebuild from active events.

The learner retrieves by platform, exact verified identifiers and a normalized
source-context key, then scores no more than a fixed candidate bound. Features
retain original text and explicitly model title tokens, sequel/roman numbers,
edition, region/language, serial and platform agreement. A regularized local
logistic ranker trained from active confirmation/retraction pairs supplies the
data-dependent contribution. Bootstrap uses neutral coefficients, so it cannot
claim calibrated probability. Exact active links are deterministic; all
generalization begins as a suggestion until held-out family evaluation supports
an automatic outcome.

## Safety and operations

No historic `Rom` ID is converted to a label. Only persisted success of a
conscious manual choice reaches the recorder. Existing manual/provider state
always wins. Model/rebuild errors return no learning result and preserve the
existing provider flow. The model and index rebuild incrementally in a task,
with a synchronous bounded snapshot only when safe. The migration must support
MariaDB, MySQL and PostgreSQL. Synthetic 100,000-row characterization is
temporary and local, never written to the development catalogue.

## Validation

Before UAT, use static TypeScript/Python checks, lint, production build, and a
local synthetic benchmark/report. Demonstrate fixed local candidate fixtures:
exact reuse, an unseen spelling variant whose rank improves after two labels,
cross-platform/edition/sequel/serial conflicts, ambiguity and retraction.
Tests are explicitly deferred until acceptance.
