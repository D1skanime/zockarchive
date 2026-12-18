# Phase 76: ZA: Downloadstatus entdoppeln und einzelne Historieneinträge entfernen - Context

**Gathered:** 2026-12-17
**Status:** Ready for planning
**Mode:** Autonomous, user-supplied decisions are locked
**ki-run job:** `261217-c206`
**Job-phase binding:** `.planning/ki-run/261217-c206.json` → `.planning/phases/76-za-downloadstatus-entdoppeln-und-einzelne-historieneintr-ge-`

<domain>
## Phase Boundary

Improve only the existing persisted browser-download order history. A single
file must not show the identical `An Browser übergeben` state both at order and
file level. An owning user may remove one eligible historical file entry in
either the game Download projection or global Download overview. This is a
durable server-side dismissal, not removal of an original file, a local browser
file, or audit data.
</domain>

<decisions>
## Implementation Decisions

- Reuse the current `dismissed_at` history lifecycle and user-scoped order
  ownership. Do not introduce a second history store or client-local hiding.
- An active server-side claim is not removable. The API must reject it without
  cancelling a native browser request; the UI must not present that removal as
  available.
- When the final visible entry of an order is dismissed, hide the order through
  its existing order-level dismissal semantics. Retain audit rows.
- Reuse the existing list-clear operation for order-wide cleanup. It remains an
  optional convenience and must keep its current active-claim protection.
- The two existing `DownloadOverview` projections are the sole UI. Its game
  scoped use and `/downloads` must stay consistent after resync, reload and
  navigation.
- For a single entry, render no aggregate status tag. For multiple entries,
  keep the order grouping and show file-specific state only, avoiding a second
  identical handoff label.
- Do not claim browser completion, local persistence, checksum verification,
  pause, cancellation, or changed browser download behavior.
- No new tests, browser automation, runtime deployment, environment changes,
  real game-data changes, or external provider requests occur before Root UAT.

### the agent's Discretion

- The exact endpoint shape, migration name, component composition, confirmation
  wording and compact responsive placement, provided existing v2 primitives and
  locale conventions are used.
</decisions>

<canonical_refs>
## Canonical References

- `AGENTS.md`
- `CLAUDE.md`
- `.planning/ki-run/261217-c206.json`
- `backend/endpoints/download_transfers.py`
- `backend/handler/database/download_order_handler.py`
- `backend/models/download_transfer.py`
- `frontend/src/v2/stores/downloadOrders.ts`
- `frontend/src/v2/services/downloadOrders.ts`
- `frontend/src/v2/components/Downloads/DownloadOverview.vue`
- `frontend/src/v2/components/GameDetails/DownloadManager.vue`
- `docs/BACKEND_ARCHITECTURE.md`
- `docs/FRONTEND_ARCHITECTURE.md`
- `docs/DOWNLOAD_OPERATIONS.md`
</canonical_refs>

<code_context>
## Existing Code Insights

`DownloadOrder.dismissed_at` already hides inactive user-owned orders and is
used by the list-clear endpoint. `DownloadOrderEntry` retains immutable plan
identity and attempt history but lacks a matching dismissal marker. The
standard UI has one shared `DownloadOverview` component, so a focused store
and service extension can keep global and ROM-scoped projections identical.
</code_context>

<deferred>
## Deferred Ideas

- Browser-native download progress, pause, cancellation, local completion and
  checksum verification remain outside ZA's observable boundary.
- Download architecture, comfort clients and replacement history views are out
  of scope.
- Tests and Storybook coverage follow only after explicit human UAT approval.
</deferred>
