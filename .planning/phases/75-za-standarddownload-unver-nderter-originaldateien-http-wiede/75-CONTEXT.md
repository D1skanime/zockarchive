# Phase 75: ZA: Standarddownload unveränderter Originaldateien, HTTP-Wiederaufnahme und ehrlicher Status - Context

**Gathered:** 2026-12-14
**Status:** Ready for planning
**Mode:** Autonomous, user-supplied decisions are locked
**ki-run job:** `261214-67de`
**Job-phase binding:** `.planning/ki-run/261214-67de.json` → `.planning/phases/75-za-standarddownload-unver-nderter-originaldateien-http-wiede`

<domain>
## Phase Boundary

Deliver the simple ZA standard download: every selected source file is handed to
the browser as one unchanged original file through an authenticated, stable,
file-version-bound delivery address. Make the HTTP representation safe for a
native browser Range resume and make the stored download order UI truthful about
what ZA can and cannot observe. Reuse the appropriate, unaccepted Phase 74
foundation after a bounded delta review. Prepare an isolated synthetic Root UAT
environment, but do not build a desktop client, expand the frozen enhanced
browser mode, run a 120 GB throughput attempt, deploy, merge, or release.

</domain>

<decisions>
## Implementation Decisions

### Delta adoption
- **D-01:** Treat `ki/za-261214-59ea` at `22b603e113336c69070721505fafbca906ddfe85`
  as reusable source code only, never as accepted work. Document inspected branch,
  commit, timestamp and clean worktree in the plan and verification.
- **D-02:** Adopt the connected durable source-version/block-evidence,
  manifest/original-plan, guarded delivery, persisted order/attempt projection,
  API and UI foundations. Use documented, reviewable cherry-picks, then correct
  only the standard-mode contract needed by this phase.
- **D-03:** Retain enhanced browser implementation only for compatibility with
  stored entries. It must be visibly dormant or require renewed authorization,
  and must not be advertised as a completed standard alternative.

### Original-file delivery and HTTP semantics
- **D-04:** A standard selection starts one native browser download for each
  original file. A source ISO stays one ISO with its original filename; ZA-created
  transfer parts, reconstruction directions and implicit ZIP wrapping are excluded.
  Existing archive parts remain unchanged files. The UI documents that browsers
  cannot guarantee restoration of source subdirectories.
- **D-05:** Reuse stored source-version and block evidence. Separate one-time
  preparation, per-byte transfer reads, and optional final verification. Never
  fully reread or rehash an unchanged source before every start or resume.
- **D-06:** Native links remain session-authorized and bound to a concrete source
  version without bearer values in URLs or logs. Reauthentication, changed rights,
  a stale source and retry must have explicit safe outcomes. Do not weaken global
  authentication rules.
- **D-07:** For the individual original-file representation, implement RFC 9110
  `Accept-Ranges: bytes`, a representation-specific strong ETag, correct 200,
  206 and 416 headers/lengths above 4 GiB, `If-Range` fallback to current full
  200, and correct `If-Match` semantics. Never combine ranges across versions;
  rejecting an unavailable immutable version as stale is permitted.

### Truthful queue UI
- **D-08:** Show planned, handed to browser, server-observed/sent, unknown/stale
  and error distinctly. Never infer local persistence, verification, completion,
  pause or cancellation after native handoff.
- **D-09:** Persist order/history projections across reloads. Per-file retry and
  duplicate-click protection are required. Explain browser multi-download
  blocking and give each affected file a usable start action. Do not retain a
  global cancellation control that cannot control a native download.
- **D-10:** Repair the affected `/downloads` and game download controls at 390 px
  without an application-wide redesign. Long names, paths, figures and actions
  must wrap or stack with no horizontal document overflow; retain the current
  desktop/tablet/broad layout and unrelated library, metadata, hero, file and
  media behavior.

### Readiness and acceptance
- **D-11:** Before Root UAT, run only typecheck, lint and build as required by
  the current job rules. Do not write tests or start any test suite before live
  approval. Do not perform agent browser inspection.
- **D-12:** Prepare a supported isolated synthetic environment with a separate
  database/queue and read-only source. Preserve only explicitly reported `$TMPDIR`
  resources for Root UAT. No real NAS, production data, browser installation or
  live metadata provider access is permitted.

### the agent's Discretion
- Exact module boundaries, endpoint shape changes, migration ordering and which
  already coherent predecessor commits form the smallest safe sequence.
- Accessible wording and existing v2 primitive composition, provided all
  customer-visible text is fully German and translation parity is maintained.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Job contract and evidence
- `AGENTS.md` — canonical checkout, ki-run, GSD and UAT rules.
- `CLAUDE.md` — architecture, documentation, code-size and verification rules.
- `/home/d1sk/ki-run/tasks/assets/za-20261214-downloadarchitektur-analyse-original.txt`
  — original R01-R10 and explicit standard-mode limits.
- `/home/d1sk/ki-run/data/reports/za-downloadarchitektur-claude-20261214-vom-nutzer.txt`
  — decision proposal, not an acceptance result.
- `/home/d1sk/ki-run/data/reports/za-downloadarchitektur-gegenpruefung-codex.md`
  — prior counter-review; reconcile it against current code.
- `/home/d1sk/ki-run/data/jobs/za/261214-59ea/closure-note-root.md`
  — accepted partial UAT facts and unresolved findings from the predecessor.

### Current and reusable implementation
- `backend/endpoints/download_manifests.py` — current delivery routes and auth boundary.
- `backend/handler/download_manifest_delivery.py` — established delivery and Range behavior.
- `backend/models/download_manifest.py`, `backend/models/download_source_version.py`,
  `backend/models/download_manifest_order.py`, `backend/models/download_transfer.py` —
  durable evidence, manifest and order ownership.
- `frontend/src/v2/composables/useBrowserDownloadQueue/nativeHandoff.ts`,
  `frontend/src/v2/composables/useBrowserDownloadQueue/transferExecution.ts` — native
  handoff and browser-mode behavior.
- `frontend/src/v2/components/Downloads/DownloadOverview.vue`,
  `frontend/src/v2/components/GameDetails/DownloadManager.vue`,
  `frontend/src/v2/stores/downloadOrders.ts` — status projection and download controls.

### Documentation that must remain aligned
- `docs/DOWNLOAD_OPERATIONS.md` — user-facing delivery and resume boundaries.
- `docs/BACKEND_ARCHITECTURE.md` — delivery, persistence and authorization architecture.
- `docs/FRONTEND_ARCHITECTURE.md` — download UI ownership and state flow.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- The predecessor branch contains 53 commits after main with the three migration
  foundations, source evidence, manifest plans, delivery, persisted orders and
  v2 projections. Its closure note confirms that the isolated fixture and one
  small native README handoff were real, while many stronger claims were not.
- Existing download delivery already has a Range/`If-Range` pattern for ZIP
  attachment delivery, but the predecessor's individual plan entry endpoint was
  not yet aligned with it.

### Established Patterns
- Backend endpoints validate and authorize while handlers own delivery policy;
  response schema changes require generated frontend contracts.
- V2 owns active screens under `frontend/src/v2/`; use established primitives,
  responsive breakpoint conventions and locale files, without touching frozen v1.

### Integration Points
- Manifest entry delivery is the standard browser address boundary.
- Persistent order attempts supply the global overview and the game projection.
- The isolated UAT fixture tools from the predecessor are reusable only after
  their resources and assumptions have been re-inventoried.

</code_context>

<specifics>
## Specific Ideas

- The user explicitly chose V1 native browser delivery as the product standard.
- Native browser resume must be checked with the real browser path rather than
  assuming JavaScript can add `If-Match` to a browser-managed request.

</specifics>

<deferred>
## Deferred Ideas

- A cross-platform comfort client, client installation, download-manager or
  browser-extension integration, OPFS prototype and a 120 GB end-to-end
  throughput proof are separate future work.
- Tests and Storybook coverage for accepted behavior are deferred until the
  human explicitly approves the UAT and ki-run asks for them.

</deferred>

---

*Phase: 75-za-standarddownload-unver-nderter-originaldateien-http-wiede*
*Context gathered: 2026-12-14*
