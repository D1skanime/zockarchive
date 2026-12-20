# Phase 80: ZA: Stable connection monitoring and slow-response investigation - Research

**Researched:** 2026-12-20
**Domain:** Vue 3 reachability coordination and controlled development request-latency investigation
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Explicit request cancellation is neutral. A lone timeout or other response-less
  failure is endpoint-level evidence, not a confirmed global outage.
- The existing heartbeat path confirms global reachability with bounded,
  coordinated retries and hysteresis. Repeated genuine reachability failures
  still surface promptly without timer leaks or overlapping polls.
- HTTP 401/403, session expiry and changed setup status retain their existing
  authentication and setup handling and are never misreported as backend offline.

- Remove automatic full-page reloads for transient false-to-true reachability
  changes so selection, an open dialog and unsaved work survive short recovery.
- Retain the existing localized global connection UI and deliberate retry action.
  Required server restart, session invalidation, setup changes and meaningful
  data refresh must continue to work through their established mechanisms.
- Late success responses and multiple mounted consumers must be versioned or
  coordinated so stale results cannot flap state or create competing recovery.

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

- Before live UAT, use only typecheck, lint and production build as static
  verification. Do not add or run tests, browser automation or a browser UAT
  harness. Root performs browser UAT on desktop and mobile after handoff.
- Update the affected architecture and operations documentation with the final
  connection contract, measured evidence and any operational recommendation.

### the agent's Discretion

None specified.

### Deferred Ideas (OUT OF SCOPE)

- Production infrastructure changes, NAS changes, Portainer configuration,
  proxy topology changes and production load testing.
- New connection settings, a parallel health service, or unrelated security work.
</user_constraints>

## Project Constraints (from AGENTS.md)

- Work only in the canonical Linux checkout, preserve unrelated worktree changes, and do not deploy, access a real NAS mount, restart Team4s, or alter Team4s. [VERIFIED: codebase grep]
- `CLAUDE.md` requires v2 work to use existing shared patterns, all user-visible strings to use complete locale parity, comments and documentation in English, and no em dash characters. [VERIFIED: codebase grep]
- Documentation must change with behavior, including concise responsible-code explanations and affected frontend/backend architecture documentation. [VERIFIED: codebase grep]
- New production files target at most 500 logical lines. Existing large files require a decomposition review rather than further monolithic growth. [VERIFIED: codebase grep]
- Before the stated live-UAT boundary, this phase may run only typecheck, lint, and production build. It must not add or run tests, browser automation, or browser UAT. [VERIFIED: 80-CONTEXT.md]

## Summary

The existing v2 path already has the correct ownership split: Axios is the only response-error event producer, the Pinia heartbeat store is shared state, and `useServerConnection` is the sole global reachability orchestrator. The defect is its classification edge: any response-less non-cancelled request dispatches `backend-offline`, and the composable immediately writes `connected=false`. This conflicts with the locked requirement because the same request may be only an endpoint timeout while `GET /heartbeat` remains available. [VERIFIED: frontend/src/services/api/index.ts, frontend/src/stores/heartbeat.ts, frontend/src/v2/composables/useServerConnection/index.ts]

The repair should retain one health system. Axios should emit neutral endpoint evidence, never a direct outage conclusion, for a response-less request. `useServerConnection` should coordinate one in-flight heartbeat confirmation at a time, apply bounded retry and hysteresis only to confirmed heartbeat failures, and invalidate stale completions by generation. A confirmed heartbeat success clears degraded state without reloading the SPA. Existing 401/403 handling, route setup authority, retry action, and stale-chunk reload behavior remain separate. [VERIFIED: frontend/src/services/api/index.ts, frontend/src/v2/composables/useServerConnection/index.ts, frontend/src/plugins/routerNavigation.ts, frontend/src/main.ts]

Owned-media responses are a credible measurement subject, not a proven root cause. The current routes authorize, read the complete owned resource into memory with `access.read()`, then return a one-item `StreamingResponse`; the checked-in nginx templates disable proxy buffering for `/api` and use a 300-second proxy read timeout. The development Compose service mounts `./Media` as the owned resource root and launches one `python main.py` backend process from its entrypoint. These facts support a bounded development experiment, but do not establish whether the observed delay is filesystem, event-loop, proxy, database, client scheduling, host contention, or network latency. [VERIFIED: backend/endpoints/roms/media.py, backend/endpoints/roms/pc_component_resources.py, backend/nginx.phase9.conf, docker-compose.yml, entrypoint.sh]

**Primary recommendation:** Keep Axios as evidence-only and make `useServerConnection` a generation-guarded, single-flight heartbeat confirmer; first capture a bounded development timing report before changing media delivery or runtime tuning. [VERIFIED: codebase grep]

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Classify a request result | Browser / Client | API / Backend | Axios can observe cancellation, HTTP status, timeout, and response absence, but cannot truthfully infer global service health from one endpoint. [VERIFIED: frontend/src/services/api/index.ts] |
| Confirm backend reachability | Browser / Client | API / Backend | The existing client heartbeat store calls the existing lightweight `/heartbeat` endpoint and owns the shared `connected` value. [VERIFIED: frontend/src/stores/heartbeat.ts, backend/endpoints/heartbeat.py] |
| Preserve UI through a short outage | Browser / Client | Frontend Server (SSR) | This is a Vue SPA with Pinia and a root-mounted v2 banner, not an SSR application. [VERIFIED: frontend/src/PGDP.vue, docs/FRONTEND_ARCHITECTURE.md] |
| Authoritative setup and session decisions | API / Backend | Browser / Client | `/setup/status` is protected and the router/setup composables consume it for route decisions; the interceptor separately owns 401 and CSRF handling. [VERIFIED: backend/endpoints/setup.py, frontend/src/v2/composables/useSetupRouteGuard/index.ts, frontend/src/services/api/index.ts] |
| Serve and measure owned media | API / Backend | CDN / Static | The backend currently authorizes and reads owned resource bytes before returning an API streaming response; the checked-in nginx templates proxy `/api`. [VERIFIED: backend/endpoints/roms/media.py, backend/nginx.phase9.conf] |
| Capture controlled development evidence | API / Backend | Browser / Client | Shell-level timings can isolate API requests without browser automation; human browser UAT remains Root-owned. [VERIFIED: 80-CONTEXT.md, AGENTS.md] |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Existing Axios client | repository lockfile managed | One `/api` client and interceptor event source | The codebase centralizes CSRF, session behavior, request bookkeeping, and reachability events here. No package change is needed. [VERIFIED: frontend/src/services/api/index.ts] |
| Existing Pinia heartbeat store | repository dependency managed | Shared heartbeat payload and reachability state | The router and v2 composable already consume this store, avoiding duplicate state. No package change is needed. [VERIFIED: frontend/src/stores/heartbeat.ts, frontend/src/plugins/routerNavigation.ts] |
| Existing Vue composable | repository dependency managed | Application-lifetime poll, confirmation, retry, and banner projection | `useServerConnection` is already the one v2 owner of the global connection UI lifecycle. No package change is needed. [VERIFIED: frontend/src/v2/composables/useServerConnection/index.ts, frontend/src/v2/components/AppShell/BackendStatusBanner.vue] |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Existing lodash `debounce` | repository dependency managed | Coalesce suspect-event confirmation | Retain or replace locally only if the single-flight coordinator makes the debounce redundant; do not add another scheduler dependency. [VERIFIED: frontend/src/v2/composables/useServerConnection/index.ts] |
| Existing FastAPI `StreamingResponse` | repository dependency managed | Current owned-media response boundary | Investigate as part of the measured media pipeline; do not assume streaming semantics remove the preceding full-memory read. [VERIFIED: backend/endpoints/roms/media.py] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Existing heartbeat confirmation | A second health endpoint or browser `navigator.onLine` | Rejected by locked scope. A separate endpoint duplicates authority; browser network status cannot establish backend health. [VERIFIED: 80-CONTEXT.md] |
| Coordinated shared state | Per-view retries or direct Axios offline mutations | Rejected because multiple consumers and late results would create competing recovery paths. [VERIFIED: 80-CONTEXT.md, frontend/src/v2/composables/useServerConnection/index.ts] |
| Evidence-first timing report | Raising timeouts, worker counts, or proxy limits | Rejected unless measurements show a narrow benefit. The phase explicitly forbids blind tuning. [VERIFIED: 80-CONTEXT.md] |

**Installation:** None. This phase must not install packages. [VERIFIED: 80-CONTEXT.md]

## Architecture Patterns

### System Architecture Diagram

```text
User action / background request
        |
        v
Axios interceptor ---------------------------------------------------+
  cancellation -> neutral                                            |
  401/403 -> existing auth / CSRF path                               |
  4xx or success -> online evidence                                  |
  5xx / response-less -> endpoint evidence only                      |
        |                                                            |
        v                                                            |
useServerConnection single-flight confirmation                       |
  generation + one probe + bounded retry/hysteresis                  |
        |                                                            |
        +--> GET /api/heartbeat --> FastAPI heartbeat --> Pinia      |
                    |                     |                          |
                    |                     +--> shared connected state|
                    v                                                |
          nginx / API proxy (if deployed)                            |
                                                                     v
Root BackendStatusBanner <--- computed !heartbeat.connected <--------+
  localized notice + deliberate retry, no automatic reconnect reload

Controlled Dev measurement (separate, read-only):
bounded owned-media GETs + lightweight heartbeat/setup/auth calls
  -> capture client timing + API/proxy/application observations
  -> classify code, host, network evidence separately
```

The diagram reflects current control points plus the planned classification change. The existing global UI is root-mounted, and its retry delegates to the heartbeat store. [VERIFIED: frontend/src/services/api/index.ts, frontend/src/v2/composables/useServerConnection/index.ts, frontend/src/v2/components/AppShell/BackendStatusBanner.vue]

### Recommended Project Structure

```text
frontend/src/
├── services/api/index.ts                         # Evidence-only interceptor events
├── stores/heartbeat.ts                            # Shared heartbeat state and probe result
├── v2/composables/useServerConnection/index.ts   # Single-flight confirmation lifecycle
└── v2/components/AppShell/BackendStatusBanner.vue # Existing localized global presentation

backend/
├── endpoints/roms/media.py                       # ROM-owned media response path under measurement
├── endpoints/roms/pc_component_resources.py      # Component-owned media response path under measurement
└── tools/                                        # Optional focused, non-runtime Dev measurement utility

docs/
├── FRONTEND_ARCHITECTURE.md                       # Connection-state contract
└── BACKEND_ARCHITECTURE.md                        # Owned-media response and operational findings
```

The optional measurement utility belongs in `backend/tools/` if durable code is justified, because repository rules reserve that directory for standalone development and test utilities. It must not become a production route, a provider caller, or an automatic load harness. [VERIFIED: CLAUDE.md, 80-CONTEXT.md]

### Pattern 1: Evidence vs. authoritative reachability

**What:** Let interceptor events carry an outcome class, then let only a completed heartbeat probe commit global offline or online state. Keep cancellation neutral and preserve direct 4xx authentication/authorization behavior. [VERIFIED: 80-CONTEXT.md, frontend/src/services/api/index.ts]

**When to use:** For every shared Axios response result that could otherwise mutate `heartbeat.connected`. [VERIFIED: frontend/src/services/api/index.ts, frontend/src/stores/heartbeat.ts]

**Implementation shape:**

```typescript
// Source: repository pattern derived from frontend/src/services/api/index.ts
// and frontend/src/v2/composables/useServerConnection/index.ts
// Illustrative contract, not copy-paste final code.
type ReachabilityEvidence = "online" | "suspect" | "response-less";

// Axios emits evidence. Cancellation, 401, and 403 retain their existing paths.
document.dispatchEvent(new CustomEvent("backend-reachability", {
  detail: { evidence: "response-less", requestId },
}));

// The singleton coordinator assigns a monotonically increasing generation.
// Only its current heartbeat completion may commit connected state.
async function confirmReachability(generation: number) {
  if (generation !== currentGeneration || activeProbe) return;
  activeProbe = heartbeat.fetchHeartbeat({ timeout: HEARTBEAT_TIMEOUT_MS });
  await activeProbe;
  if (generation === currentGeneration) applyConfirmedProbeResult();
}
```

**Required invariants:**

- A request cancellation, 401, or 403 cannot transition the global state to offline. [VERIFIED: 80-CONTEXT.md, frontend/src/services/api/index.ts]
- One response-less request starts or joins confirmation rather than directly setting offline. [VERIFIED: 80-CONTEXT.md]
- Only the latest coordinated probe can commit a transition, so a late prior success cannot clear a newer confirmed outage. [VERIFIED: 80-CONTEXT.md]
- Recovery changes presentation only. It does not reload the page, erase component state, or replicate bootstrap/setup/auth state handling. [VERIFIED: 80-CONTEXT.md, frontend/src/main.ts]
- Poll scheduling must retain one timer and no overlapping probe after manual retry, passive evidence, or unmount/remount. [VERIFIED: 80-CONTEXT.md, frontend/src/v2/composables/useServerConnection/index.ts]

### Pattern 2: Bounded, evidence-producing development measurement

**What:** Run a finite sequence against development-only, synthetic or already-approved development media and write a sanitized report containing request identity class, status, byte count, client connect/TTFB/total timings where available, concurrency, and process/proxy observations. [VERIFIED: 80-CONTEXT.md]

**When to use:** Before proposing a backend, proxy, or delivery change. [VERIFIED: 80-CONTEXT.md]

**Recommended run matrix:**

| Run | Bounded input | Concurrent work | Lightweight control | Decision use |
|-----|---------------|-----------------|---------------------|--------------|
| Baseline | One small and one representative existing Dev owned-media URL | 1 | `/api/heartbeat` | Establish normal endpoint and control timings. [VERIFIED: backend/endpoints/roms/media.py, backend/endpoints/heartbeat.py] |
| Contention | Same fixed media URLs, fixed small concurrency such as 2 then 4 | Media only | `/api/heartbeat` sampled before/during/after | Determine whether status traffic changes while media work is active. [ASSUMED] |
| Route comparison | ROM-owned and component-owned media of recorded byte sizes | Same bounded concurrency | Authorized `/api/setup/status` or an authenticated current-user call, only if a disposable Dev session is available | Separate route-specific work from generic status latency. [VERIFIED: backend/endpoints/roms/media.py, backend/endpoints/roms/pc_component_resources.py, backend/endpoints/setup.py] |
| Repetition | Repeat each bounded run a small fixed number of times | No increasing load | `/api/heartbeat` | Report spread, not only the fastest value. [ASSUMED] |

Record no production URLs, cookies, bodies, user names, library paths, provider calls, or copied production media. Use a disposable development account/session only when authentication is required, redact command output, and stop a run if the Dev instance becomes unhealthy. [VERIFIED: AGENTS.md, 80-CONTEXT.md]

**Example shell timing shape:**

```bash
# Development-only template. Supply no credentials in shell history or reports.
# Fixed URL list must contain only approved synthetic or existing Dev media.
curl --silent --show-error --output /dev/null \
  --write-out '%{http_code} %{size_download} %{time_connect} %{time_starttransfer} %{time_total}\n' \
  --max-time <bounded-seconds> \
  '<development-api-url>'
```

The final plan must use an approved Dev endpoint and authentication mechanism without printing secrets. It must not execute this template against production. [VERIFIED: AGENTS.md, 80-CONTEXT.md]

### Anti-Patterns to Avoid

- **Direct `backend-offline` on every response-less Axios error:** A single endpoint timeout becomes a false global outage. Emit evidence and confirm through heartbeat. [VERIFIED: frontend/src/services/api/index.ts, 80-CONTEXT.md]
- **Automatic `window.location.reload()` on reconnect:** It destroys transient interaction state and is explicitly prohibited for this recovery path. Keep the stale-Vite-chunk reload guard distinct. [VERIFIED: frontend/src/v2/composables/useServerConnection/index.ts, frontend/src/main.ts, 80-CONTEXT.md]
- **A per-component health poll:** It creates duplicate state, timers, and recovery races. The root banner/composable already owns the application lifecycle. [VERIFIED: frontend/src/PGDP.vue, frontend/src/v2/composables/useServerConnection/index.ts]
- **Treating WebSocket close as outage proof:** The binding diagnosis says a close near navigation is not server-failure evidence. [VERIFIED: 80-CONTEXT.md]
- **Tuning nginx workers, timeout values, or infrastructure before evidence:** This phase forbids blind worker/timeout changes and excludes production topology. [VERIFIED: 80-CONTEXT.md]

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Global health state | A parallel health store, route guard, or endpoint | Existing heartbeat store plus `useServerConnection` | The router, banner, and bootstrap already share this contract. [VERIFIED: frontend/src/stores/heartbeat.ts, frontend/src/plugins/routerNavigation.ts, frontend/src/v2/composables/useServerConnection/index.ts] |
| Session recovery | A connection-specific login/setup reset | Existing Axios 401/403, CSRF, setup-status, and route-guard flows | They retain auth and setup semantics separately from availability. [VERIFIED: frontend/src/services/api/index.ts, frontend/src/v2/composables/useSetupRouteGuard/index.ts] |
| Global notification UI | A new offline screen or toast system | Existing `BackendStatusBanner`, `ZABtn`, and locale keys | The global component is already mounted above auth and app shells and includes deliberate retry. [VERIFIED: frontend/src/PGDP.vue, frontend/src/v2/components/AppShell/BackendStatusBanner.vue] |
| Latency benchmark platform | Browser automation, external monitoring, or a production load rig | Bounded Dev-only timing capture and manual Root UAT | The phase explicitly prohibits the former approaches before UAT. [VERIFIED: 80-CONTEXT.md] |

**Key insight:** Distinguish observation from authority. Axios observes a request, heartbeat confirms service reachability, and route/session logic owns authentication and setup. [VERIFIED: frontend/src/services/api/index.ts, frontend/src/stores/heartbeat.ts, frontend/src/v2/composables/useSetupRouteGuard/index.ts]

## Common Pitfalls

### Pitfall 1: Late probes flap shared state

**What goes wrong:** A slow earlier heartbeat resolves after a later failure or recovery and overwrites the current state. [VERIFIED: 80-CONTEXT.md]

**Why it happens:** The current composable has a debounce and a self-rescheduling poll but no explicit generation or single-flight guard across passive evidence, retry, and scheduled polling. [VERIFIED: frontend/src/v2/composables/useServerConnection/index.ts]

**How to avoid:** Give each coordinated decision a monotonic generation, coalesce callers onto one probe, and accept a result only if it is still the active generation. Clear/reschedule only the owner timer. [VERIFIED: 80-CONTEXT.md]

**Warning signs:** More than one heartbeat starts during a short event burst, `connected` alternates after requests have settled, or state changes after the consumer that initiated a probe is gone. [ASSUMED]

### Pitfall 2: Conflating outage, authorization, setup, and stale chunks

**What goes wrong:** A user is routed to login/setup or the page reloads when only media was slow. [VERIFIED: 80-CONTEXT.md]

**Why it happens:** The current system has distinct valid flows: 401 redirects, CSRF 403 refreshes, `/setup/status` is route authority, and Vite chunk errors permit a once-only reload. [VERIFIED: frontend/src/services/api/index.ts, frontend/src/v2/composables/useSetupRouteGuard/index.ts, frontend/src/main.ts]

**How to avoid:** Preserve those branches exactly and restrict the connection change to confirmation of response-less and 5xx endpoint evidence. [VERIFIED: 80-CONTEXT.md]

**Warning signs:** A changed setup snapshot has no effect after recovery, a 403 displays offline UI, or a normal reconnect calls `location.reload`. [VERIFIED: frontend/src/services/api/index.ts, frontend/src/v2/composables/useServerConnection/index.ts]

### Pitfall 3: Calling a full read a streaming fix

**What goes wrong:** A response labelled `StreamingResponse` is assumed to isolate status requests even though owned media is first fully read into a byte object. [VERIFIED: backend/endpoints/roms/media.py, backend/endpoints/roms/pc_component_resources.py]

**Why it happens:** Both owned-media routes currently call `access.read()` before passing `iter([content])` to `StreamingResponse`. [VERIFIED: backend/endpoints/roms/media.py, backend/endpoints/roms/pc_component_resources.py]

**How to avoid:** Measure size and concurrent status behavior first; if a code change is justified, preserve authorization, `Content-Length`, MIME, disposition, and `nosniff` headers while moving only the proven bottleneck. [VERIFIED: backend/endpoints/roms/media.py, 80-CONTEXT.md]

**Warning signs:** Media timing rises with object size, heartbeat TTFB rises only during concurrent media, or process CPU/memory/file I/O correlates with the delay. [ASSUMED]

### Pitfall 4: Measuring the wrong deployment path

**What goes wrong:** A result from direct Dev ports is presented as nginx or production evidence. [VERIFIED: docker-compose.yml, backend/nginx.phase9.conf, 80-CONTEXT.md]

**Why it happens:** The Dev Compose file exposes backend port 5000 and starts a development shell/entrypoint, while nginx configuration exists as checked-in deployment templates. [VERIFIED: docker-compose.yml, entrypoint.sh, backend/nginx.phase9.conf]

**How to avoid:** Label each sample with direct API versus proxy path and environment identity. Do not extrapolate Dev measurements to Portainer or production. [VERIFIED: 80-CONTEXT.md]

**Warning signs:** The report omits request origin, proxy presence, media byte size, concurrency, or host conditions. [ASSUMED]

## Code Examples

### Existing setup status timeout

```typescript
// Source: frontend/src/services/api/setup.ts
function getStatus() {
  return api.get<SetupRecoverySnapshot>("/setup/status", { timeout: 5000 });
}
```

This short endpoint-specific timeout is endpoint evidence, not sufficient proof that the whole backend is down. [VERIFIED: frontend/src/services/api/setup.ts, 80-CONTEXT.md]

### Existing owned-media read boundary

```python
# Source: backend/endpoints/roms/media.py
with open_owned_access(..., StorageOperation.READ, media.owned_path) as access:
    content = access.read()
return StreamingResponse(iter([content]), media_type=media.mime_type, headers={...})
```

The measurement report must distinguish the authorization/read step from response transmission. [VERIFIED: backend/endpoints/roms/media.py]

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| A response-less Axios error directly emits `backend-offline`; reconnect triggers full reload. | Phase 80 should make response-less errors evidence-only and preserve state after confirmed recovery. | Planned in this phase. [VERIFIED: 80-CONTEXT.md] | Prevents false outage UI and protects in-progress SPA state. [VERIFIED: 80-CONTEXT.md] |
| Root UI reloads once for a stale Vite chunk import. | Keep the stale-chunk guard unchanged and separate from reachability recovery. | Existing. [VERIFIED: frontend/src/main.ts] | A necessary asset-version recovery remains available without treating it as connection logic. [VERIFIED: frontend/src/main.ts] |

**Deprecated/outdated:**

- Automatic full-page reload for `heartbeat.connected` false-to-true transition is incompatible with the locked recovery behavior and must be removed only from `useServerConnection`. [VERIFIED: frontend/src/v2/composables/useServerConnection/index.ts, 80-CONTEXT.md]

## Measurement and Evidence Plan

### Before/after evidence contract

| Evidence | Before change | After change / investigation result | Acceptance boundary |
|----------|---------------|-------------------------------------|---------------------|
| Connection classification | Record event sequence for cancellation, one response-less endpoint failure, heartbeat result, 401, 403, 5xx, and late probe completion. [VERIFIED: 80-CONTEXT.md] | Show that only heartbeat-confirmed failure displays offline and that a confirmed recovery does not reload. [VERIFIED: 80-CONTEXT.md] | Root performs desktop/mobile browser UAT after handoff. [VERIFIED: 80-CONTEXT.md] |
| UI-state preservation | Record a manual Dev scenario with selection, open dialog, and unsaved field before a short recoverable interruption. [VERIFIED: 80-CONTEXT.md] | Root verifies the same state survives recovery and retry remains intentional. [VERIFIED: 80-CONTEXT.md] | No agent browser automation or browser UAT. [VERIFIED: 80-CONTEXT.md] |
| Media/status latency | Record fixed Dev media identity class, byte size, direct/proxy path, concurrency, timing fields, and host/process observations. [VERIFIED: 80-CONTEXT.md] | Compare the same matrix after only an evidenced code change, or publish the operational recommendation with no code change. [VERIFIED: 80-CONTEXT.md] | Bounded Dev-only data; no production, NAS, provider, or load testing. [VERIFIED: AGENTS.md, 80-CONTEXT.md] |
| Static quality | Record baseline status without invoking tests. [VERIFIED: 80-CONTEXT.md] | Record frontend typecheck, relevant Trunk lint/format check, and production build after implementation. [VERIFIED: 80-CONTEXT.md, CLAUDE.md] | No tests added or run before live UAT. [VERIFIED: 80-CONTEXT.md] |

### Controlled development measurement procedure

1. Define a small immutable input manifest containing only approved Dev media identifiers, response size buckets, path type, fixed concurrency, and an upper request/time budget. Do not store cookies, source paths, production identifiers, or response bodies. [VERIFIED: AGENTS.md, 80-CONTEXT.md]
2. Capture baseline controls, then bounded media-only contention, then mixed media plus heartbeat/status controls. Use the identical manifest for any after comparison. [VERIFIED: 80-CONTEXT.md]
3. Capture client-side elapsed/TTFB fields where available, HTTP status, bytes, backend application logs or safe process observations, and proxy path identity. Treat each factor as correlation until an isolated comparison proves causation. [ASSUMED]
4. Stop after the fixed budget or any Dev instability. Do not change Docker, nginx, Portainer, NAS, worker count, timeouts, production configuration, or provider state as part of measurement. [VERIFIED: AGENTS.md, 80-CONTEXT.md]
5. State one of two conclusions: a narrowly measured change protects lightweight status traffic, or code cause remains unproven and the report gives the bounded operational recommendation. [VERIFIED: 80-CONTEXT.md]

### Documentation targets

- Update `docs/FRONTEND_ARCHITECTURE.md` request lifecycle and startup/reachability description with the evidence-versus-confirmation contract, no-reload recovery behavior, timer ownership, and preserved 401/403/setup branches. [VERIFIED: docs/FRONTEND_ARCHITECTURE.md, 80-CONTEXT.md]
- Update `docs/BACKEND_ARCHITECTURE.md` in the API/media delivery or operations section with exact measured environment, route classes, observations, limits, and the evidence-backed remedy or remaining boundary. [VERIFIED: docs/BACKEND_ARCHITECTURE.md, 80-CONTEXT.md]
- Add concise comments only where a non-obvious invariant remains, such as generation ownership or why media timing is diagnostic rather than availability authority. Do not add historical phase references as substitute documentation. [VERIFIED: CLAUDE.md]

## Suggested Plan Shape

Use no more than six implementation plans:

1. Establish the evidence vocabulary and a single-flight, generation-guarded confirmation state machine in the interceptor, heartbeat store, and `useServerConnection`; remove only reconnect reload behavior.
2. Preserve and explicitly audit auth, setup-status, router, banner, and stale-chunk boundaries; retain locale behavior unless user-visible text changes.
3. Define and run the bounded development measurement protocol with an auditable, sanitized before report. This is not browser automation and does not alter runtime infrastructure.
4. Apply one narrowly evidenced media/request-path change only if the report shows a code-level bottleneck; otherwise publish the operational finding without speculative code tuning.
5. Update frontend/backend architecture documentation and evidence artifacts with the final contract and comparison.
6. Run only typecheck, scoped lint/format, and production build before Root's desktop/mobile live UAT handoff.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | A fixed small concurrency sequence such as 2 then 4 requests is sufficient to reveal an initial contention signal without becoming a load test. | Measurement and Evidence Plan | The run may be too weak or too disruptive; Root must approve exact bounds for the Dev environment. |
| A2 | Available client timing fields plus safe process/proxy observations can distinguish useful correlations among client, proxy, application, and filesystem stages. | Measurement and Evidence Plan | The report could over-attribute latency without additional instrumentation. |
| A3 | CPU, memory, or file-I/O correlation is a useful warning sign for the current full-read media route. | Common Pitfalls | Correlation may not identify the actual bottleneck. |

## Open Questions

1. **Which approved Dev media identifiers and response-size buckets are available for the fixed run manifest?**
   - What we know: The phase permits synthetic or existing development data only and forbids production data. [VERIFIED: 80-CONTEXT.md]
   - What's unclear: No safe fixture identity or size inventory was supplied in phase artifacts. [VERIFIED: codebase grep]
   - Recommendation: Make this an explicit executor checkpoint before measurement, recording only sanitized size buckets and opaque identifiers.

2. **Does the observed five-second setup-status event occur on direct API, the deployed proxy path, or both?**
   - What we know: The binding diagnosis records a roughly five-second setup-status completion while parallel media was slow and heartbeat/auth/config continued to succeed. [VERIFIED: 80-CONTEXT.md]
   - What's unclear: Current phase material has no per-hop timing trace or proxy identity for that event. [VERIFIED: codebase grep]
   - Recommendation: Label every measurement with direct/proxy path and do not make a production claim from development results.

3. **Is a code change to owned-media delivery justified after baseline comparison?**
   - What we know: The current owned-media routes fully read bytes before response transmission. [VERIFIED: backend/endpoints/roms/media.py, backend/endpoints/roms/pc_component_resources.py]
   - What's unclear: Whether that work causes the observed status latency in the target environment. [VERIFIED: 80-CONTEXT.md]
   - Recommendation: Gate any delivery refactor on a repeated before/after measurement; otherwise document the operational boundary only.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|-------------|-----------|---------|----------|
| Existing frontend Node toolchain | Static typecheck, lint, build | Not probed, because this research performs no verification command. [VERIFIED: 80-CONTEXT.md] | Not recorded | Execution plan checks it before static gates. |
| Existing development API and disposable authenticated session | Optional bounded timing capture | Not probed, because this research must not run browser or deployment work. [VERIFIED: 80-CONTEXT.md] | Not recorded | Produce a blocked/inconclusive measurement note; do not use production. |
| Docker/Compose, nginx, Portainer, NAS | Not required for code planning | Intentionally not probed or changed. [VERIFIED: AGENTS.md, 80-CONTEXT.md] | Not applicable | No fallback, these are out of scope. |

**Missing dependencies with no fallback:** None established by read-only research. A missing disposable Dev session blocks only the optional measurement, not the connection-state implementation. [VERIFIED: 80-CONTEXT.md]

**Missing dependencies with fallback:** Development measurement can end in an honest inconclusive operational report rather than speculative performance changes. [VERIFIED: 80-CONTEXT.md]

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | Existing Vitest and pytest infrastructure exists, but is deliberately excluded before live UAT. [VERIFIED: frontend/src/v2/composables/useServerConnection/index.test.ts, frontend/src/stores/heartbeat.test.ts, 80-CONTEXT.md] |
| Config file | Existing project configuration, not inspected for execution because tests must not run. [VERIFIED: 80-CONTEXT.md] |
| Quick run command | Not permitted before live UAT. [VERIFIED: 80-CONTEXT.md] |
| Full suite command | Not permitted before live UAT. [VERIFIED: 80-CONTEXT.md] |

### Phase Requirements to Static Verification Map

| Behavior | Pre-UAT verification | Manual acceptance owner |
|----------|----------------------|-------------------------|
| Confirmed outage only after coordinated heartbeat failure | Typecheck, scoped lint/format, production build, and code/evidence review only. [VERIFIED: 80-CONTEXT.md] | Root desktop/mobile live UAT. [VERIFIED: 80-CONTEXT.md] |
| Recovery preserves transient UI state | Typecheck, scoped lint/format, production build only. [VERIFIED: 80-CONTEXT.md] | Root desktop/mobile live UAT. [VERIFIED: 80-CONTEXT.md] |
| Measured status traffic remains independent only if evidence proves a change | Bounded Dev timing record plus static gates. [VERIFIED: 80-CONTEXT.md] | Root reviews report and performs browser UAT. [VERIFIED: 80-CONTEXT.md] |

### Wave 0 Gaps

- Do not add a test or browser harness before live UAT. Post-UAT regression coverage, if authorized, must be a separate follow-up decision. [VERIFIED: 80-CONTEXT.md]

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | Yes | Preserve existing 401 handling, session-cookie removal, CSRF refresh, and authenticated protected routes. [VERIFIED: frontend/src/services/api/index.ts, backend/endpoints/setup.py] |
| V3 Session Management | Yes | Do not let outage coordination clear sessions or fabricate a healthy session after recovery. [VERIFIED: 80-CONTEXT.md, frontend/src/services/api/index.ts] |
| V4 Access Control | Yes | Keep `/setup/status` and owned-media routes under existing protected-route scopes. [VERIFIED: backend/endpoints/setup.py, backend/endpoints/roms/media.py] |
| V5 Input Validation | Yes | Measurement input manifests must be fixed and sanitized; backend route validation remains authoritative. [VERIFIED: 80-CONTEXT.md] |
| V6 Cryptography | No new cryptographic feature | Do not introduce custom cryptography or log session secrets. [VERIFIED: AGENTS.md] |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Diagnostics expose cookies, library paths, or response bodies | Information Disclosure | Sanitize reports, use opaque Dev identifiers, and do not print credentials or production data. [VERIFIED: AGENTS.md, 80-CONTEXT.md] |
| Connection UI bypasses a session or setup transition | Elevation of Privilege | Preserve interceptor 401/403 and protected setup-status paths; availability state is not authorization state. [VERIFIED: frontend/src/services/api/index.ts, backend/endpoints/setup.py] |
| Media optimization bypasses authorization | Elevation of Privilege | Keep existing `protected_route`, visibility check, and owned-storage access before any delivery change. [VERIFIED: backend/endpoints/roms/media.py] |

## Sources

### Primary (HIGH confidence)

- `frontend/src/services/api/index.ts` - Axios timeout, cancellation, event, 401, and 403 behavior.
- `frontend/src/stores/heartbeat.ts` - Shared heartbeat state and current failure classification.
- `frontend/src/v2/composables/useServerConnection/index.ts` - Polling, debounce, reconnect reload, and retry ownership.
- `frontend/src/v2/components/AppShell/BackendStatusBanner.vue` and `frontend/src/PGDP.vue` - Root global UI and deliberate retry.
- `frontend/src/services/api/setup.ts`, `frontend/src/v2/composables/useSetupRouteGuard/index.ts`, and `backend/endpoints/setup.py` - Setup-status timeout and authority.
- `backend/endpoints/roms/media.py`, `backend/endpoints/roms/pc_component_resources.py`, `backend/nginx.phase9.conf`, `backend/nginx.phase10.conf`, `docker-compose.yml`, and `entrypoint.sh` - Current media/proxy/development pipeline.
- `AGENTS.md`, `CLAUDE.md`, and `80-CONTEXT.md` - Scope, UAT, safety, documentation, and code-size constraints.

### Secondary (MEDIUM confidence)

- `docs/FRONTEND_ARCHITECTURE.md` and `docs/BACKEND_ARCHITECTURE.md` - Existing documented architecture anchors to update.

### Tertiary (LOW confidence)

- None. Assumptions are explicitly recorded in the Assumptions Log.

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH, all proposed building blocks are existing repository code and no dependency change is needed.
- Architecture: HIGH, source inspection traces the exact interceptor, store, composable, setup, UI, backend media, nginx-template, and development entrypoint boundaries.
- Pitfalls: HIGH for identified current behaviors, MEDIUM for performance-correlation diagnostics because no Dev measurement has run.

**Research date:** 2026-12-20
**Valid until:** 2027-01-19, unless the connection/media pipeline changes first.
