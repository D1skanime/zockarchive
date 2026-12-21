# Phase 80: Stable connection monitoring and slow-response investigation - Context

**Gathered:** 2026-12-20
**Status:** Ready for planning

## Job Binding

This phase is the complete GSD execution context for ki-run job
`261220-881c`. Its canonical binding is
`.planning/ki-run/261220-881c.json`, which contains this phase's relative
directory and no unrelated job state.

<domain>
## Phase Boundary

Make the existing v2 connection path distinguish a confirmed backend outage from
one failed or slow request, preserve in-progress UI state through a short outage,
and investigate the observed media-response latency with controlled development
measurements. The work reuses the central Axios interceptor, heartbeat store and
`useServerConnection`; it does not add a second health system, alter production
infrastructure, or make a claim about the latency cause without evidence.
</domain>

<decisions>
## Implementation Decisions

### Reachability classification
- Explicit request cancellation is neutral. A lone timeout or other response-less
  failure is endpoint-level evidence, not a confirmed global outage.
- The existing heartbeat path confirms global reachability with bounded,
  coordinated retries and hysteresis. Repeated genuine reachability failures
  still surface promptly without timer leaks or overlapping polls.
- HTTP 401/403, session expiry and changed setup status retain their existing
  authentication and setup handling and are never misreported as backend offline.

### Recovery behaviour
- Remove automatic full-page reloads for transient false-to-true reachability
  changes so selection, an open dialog and unsaved work survive short recovery.
- Retain the existing localized global connection UI and deliberate retry action.
  Required server restart, session invalidation, setup changes and meaningful
  data refresh must continue to work through their established mechanisms.
- Late success responses and multiple mounted consumers must be versioned or
  coordinated so stale results cannot flap state or create competing recovery.

### Latency investigation and remedy
- Trace controlled development requests across browser concurrency, media size,
  proxy/backend handling, worker/event-loop use, database/filesystem work, mount
  latency, setup status and heartbeat. Separate proven code, host and network
  factors in the report.
- Measure bounded synthetic or existing development data, including concurrent
  media/hero changes plus lightweight status/auth calls. Do not copy production
  game data, run production load tests, call metadata providers, or blindly raise
  timeouts or worker counts.
- Apply a narrowly evidenced product change only where measurements demonstrate
  it helps status traffic remain independent of media work; otherwise document
  the operational recommendation and remaining boundary honestly.

### Delivery and evidence
- Before live UAT, use only typecheck, lint and production build as static
  verification. Do not add or run tests, browser automation or a browser UAT
  harness. Root performs browser UAT on desktop and mobile after handoff.
- Update the affected architecture and operations documentation with the final
  connection contract, measured evidence and any operational recommendation.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/src/services/api/index.ts` is the sole Axios response-error event
  source; `setup.ts` supplies the currently short setup-status timeout.
- `frontend/src/v2/composables/useServerConnection/` owns the global connection
  presentation and already consumes the heartbeat state.
- The backend already has owned-media content routes and documented async/
  streaming boundaries, including direct serving and proxy-aware responses.

### Established Patterns
- Pinia holds shared reactive state and v2 composables own lifecycle cleanup.
- Backend API schemas remain authoritative; an API-shape change requires
  generated frontend contracts.
- The repository's pre-UAT rule permits static quality gates only.

### Integration Points
- Connection classification must remain inside the existing interceptor,
  heartbeat store and `useServerConnection` path.
- Media measurement follows the existing owned-media content route and current
  development stack, without adding an alternate runtime or health endpoint.
</code_context>

<specifics>
## Specific Ideas

The 19 December read-only production diagnosis is binding input: a setup-status
request ended after approximately five seconds while parallel media requests
completed slowly and heartbeat/auth/config calls continued to succeed. A closed
WebSocket near navigation is not by itself server-failure evidence.
</specifics>

<deferred>
## Deferred Ideas

- Production infrastructure changes, NAS changes, Portainer configuration,
  proxy topology changes and production load testing.
- New connection settings, a parallel health service, or unrelated security work.
</deferred>
