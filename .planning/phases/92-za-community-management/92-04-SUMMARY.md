---
phase: 92
plan: 04
subsystem: editorial-selection
provides:
  - Actor- and credential-bound catalog, contribution and conflict selections.
  - Bounded, revision-bound asynchronous review and translation-assignment previews.
affects: [92-05, 92-06, 92-08]
---

# Editorial selection and preview

Filtered selections store membership server-side in 100-record batches and
check it in both directions before becoming ready. Explicit and page-level
membership changes are capped at 100 identities; exclusions and changes advance
the selection revision and invalidate the preview. The selection is bound to
the actor, credential, current rights, curation gate, namespace, generation,
projection version and normalized filters. Workers recheck these boundaries.
Catalog, contribution and conflict selection use their existing list predicates;
identity candidates and recorded conflicts remain distinguishable.

Preview runs asynchronously against a consistent database snapshot, checks
selected revisions and membership in bounded pages, and retains at most ten safe
identity examples. It records action, eligible and excluded counts, zero catalog
field changes, and known conflict and individual-review counts for conflict
selections. Counts unavailable for other targets are explicitly unknown.
Review reservation and translation assignment preview do not train a model,
change a catalog field or authorize publication. Confirmation, execution,
individual outcomes and guarded reversal belong to Plan 05 and are not yet
provided. Selection deletion is restricted to unexecuted states.

Small isolated MariaDB 11 and PostgreSQL 16 observations covered a 1030-field
selection, exclusions, preview progress boundary, changed-revision rejection,
explicit catalog selection and a mixed three-source conflict selection. Minimal
schema migration upgrade/downgrade succeeded on both databases. Scoped Trunk,
frontend typecheck and build passed; all 18 locale files passed parity and
ordering checks. Details and resource figures are in 92-RESEARCH.md. No tests,
browser, live provider or durable runtime was used. Concurrent writers, actual
queue crash recovery, long-lived snapshot cost and the separately gated
100000/500000 runs remain unverified.

The filtered and explicit server-side paths now cap each materialized selection
at 500,000 stored members, including exclusions. The interface explains the
limit in all 18 supported locales. A deliberately tiny substituted threshold
exercised the rejection path; this is not a large-capacity measurement. Scoped
Trunk, frontend typecheck and production build passed. A scheduled bounded
cleanup now expires abandoned ready/failed/stale selections after seven days;
an explicit reset also marks them for deferred cleanup. Job and publication
history and active builders are preserved. Small examples on MariaDB and
PostgreSQL checked restart across batches and a concurrent job confirmation;
migration 0198 upgraded and downgraded on minimal schemas. The per-actor quota
is five live unlinked selections plus five awaiting cleanup. A bounded
recovery interface allows explicit discard without exposing stored filters.
Small observations on both engines checked concurrent allocation, ownership,
credential isolation and quota recovery after cleanup.
