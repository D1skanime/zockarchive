---
phase: 80
plan: "04"
owner: Root
scope: live-dev-manual-uat
status: ready-for-root
---

# Phase 80 Live Dev UAT Handoff

## Evidence boundary

This handoff records static evidence only. Root owns every live Dev check below.
No browser, browser automation, browser harness, test command, deployment,
Docker, Portainer, NAS, provider, or production action was performed by the
executor.

The delivery conclusion is limited to
[`docs/analysis/phase80-connection-latency-measurement.md`](../../../docs/analysis/phase80-connection-latency-measurement.md):
the Dev-only preflight was inconclusive, issued zero requests, and created no
manifest digest. It establishes no media-latency cause or production conclusion.
No media route, timeout, worker, proxy, storage, Docker, Portainer, or
infrastructure setting was changed.

## Static evidence

| Command | Actual outcome |
| --- | --- |
| `cd frontend && npm run typecheck` | Passed. |
| `trunk check -- frontend/src/services/api/index.ts frontend/src/stores/heartbeat.ts frontend/src/v2/composables/useServerConnection/index.ts docs/FRONTEND_ARCHITECTURE.md docs/BACKEND_ARCHITECTURE.md` | Passed, 5 files checked. |
| `cd frontend && npm run build` | Passed. Existing warnings remained for `:deep` CSS syntax, direct `eval` in `vue3-pdf-app`, and chunks above the configured size warning threshold. |

No Python compilation was required because Plan 80-03 left backend routes
unchanged.

## New or changed

- Axios outcomes are evidence: canceled requests are neutral, and one
  response-less or non-heartbeat 5xx failure triggers a coordinated heartbeat
  confirmation rather than an immediate global offline state.
- The app-lifetime `useServerConnection` coordinator owns the shared heartbeat
  decision, suppresses stale probe results, requires two current failed probes
  before offline, and retains an explicit retry action.
- Confirmed recovery preserves the current SPA instead of reloading it.
- The architecture documents record the media investigation's no-change
  boundary and the exact evidence required before a future delivery change.

## Only rearranged, must look unchanged

None. This plan contains no UI refactor or visual rearrangement.

## Root manual live Dev scenarios

Run every applicable scenario on desktop and mobile. Use the normal authenticated
Dev environment and record the observed result without treating a failed setup,
session, or media condition as a connection verdict.

### Desktop

1. Start with a selected item, an open dialog, and unsaved input. Cancel a
   request through the normal UI. Confirm there is no offline banner and the
   in-progress UI remains intact.
2. Cause one response-less failure from a non-heartbeat endpoint while heartbeat
   remains successful. Confirm the localized offline banner does not appear.
3. Create repeated genuine heartbeat failures. Confirm the localized offline
   banner appears only after confirmation, and use its deliberate retry action.
4. Restore heartbeat reachability. Confirm the banner clears without a page
   reload and that the selection, open dialog, and unsaved input remain.
5. Exercise the established 401/session-expiry and ordinary or CSRF 403 paths.
   Confirm their login, token-refresh, and caller-owned error behavior remains
   authoritative rather than showing an offline verdict.
6. Exercise a setup-status transition. Confirm the established setup route and
   status behavior remains authoritative.
7. Interact with real media and hero content. Assess responsiveness only against
   the measurement limits above: the preflight made zero requests and does not
   establish a delivery cause or a production expectation.

### Mobile

1. Repeat the cancellation and single response-less failure scenarios. Confirm
   that neither produces the localized offline banner.
2. Repeat repeated heartbeat failure, deliberate retry, and recovery. Confirm
   that the banner behavior is localized and recovery preserves the current SPA
   state without reloading.
3. Repeat the 401/session-expiry, 403, and setup-status scenarios. Confirm the
   existing session, authorization, and setup branches remain distinct from
   availability state.
4. Interact with real media and hero content at the mobile viewport. Record
   observations without inferring a delivery cause from this UAT.

## Deferred work

Post-UAT direct regression tests are intentionally deferred. They require
explicit authorization after Root accepts this live UAT.
