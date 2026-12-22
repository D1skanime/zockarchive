---
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
status: complete
---

# Catalog game display, immediate refresh, and link controls summary

## Delivered

- The initial ROM detail route now sends the active UI locale to the canonical
  detail response. The overview and description editor consume the resulting
  server catalog projection, preserving local, catalog, provider precedence
  and server-reported source and resolved locale.
- Clearing a manual description now persists the deliberate null override and
  waits for the canonical ROM refresh before the editor closes. A stale local
  description can no longer remain visible until a browser reload.
- The detail response now exposes a bounded persisted catalog-link decision.
  The overview displays its namespace and identity, and an administrator can
  confirm rejection of an accepted link through the existing protected endpoint.
  Rejected and ambiguous cases remain visibly unlinked and are not auto-linked.
- OpenAPI types and the metadata catalog, backend, frontend, and Root-UAT
  documentation were updated.

## Verification

- `uv run python -m compileall -q` passed for the changed backend modules.
- `npm run typecheck` passed.
- Scoped `trunk check` and `git diff --check` passed.
- `npm run build` compiled the application bundle, then failed in the existing
  VitePWA close-bundle configuration because Workbox found neither precache nor
  runtime caching input. No product code, PWA setting, test, browser automation,
  deployment, or runtime data was changed to work around that unrelated build
  configuration failure.

## Root-UAT follow-up

1. With snapshot generation 2 active, open ROM 24, switch between German and
   English, and confirm the original ZA fixture text and catalog provenance.
2. Save a local German description, verify manual provenance, then select
   **Clear manual override** and confirm the catalog fallback appears without
   reload.
3. On the overview's Community metadata catalog card, confirm the accepted
   `za.fixture` link. Reject it through **Remove** and its confirmation, then
   activate the ambiguous fixture and run the ordinary refresh. The card must
   stay **Not linked**, with no automatic Ultimate Edition association.
