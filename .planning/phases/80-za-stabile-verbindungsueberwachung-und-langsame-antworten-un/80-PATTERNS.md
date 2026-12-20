# Phase 80: ZA Stable Connection Monitoring and Slow-Response Investigation - Pattern Map

**Mapped:** 2026-12-20  
**Files analyzed:** 10 planned or conditionally planned files  
**Analogs found:** 10 / 10

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `frontend/src/services/api/index.ts` | service | request-response, event-driven | itself, response interceptor at lines 53-166 | exact existing integration point |
| `frontend/src/stores/heartbeat.ts` | store | request-response | itself, `fetchHeartbeat` at lines 80-106 | exact existing authority |
| `frontend/src/v2/composables/useServerConnection/index.ts` | hook | event-driven, request-response | itself, singleton installation and poll at lines 41-100 | exact existing lifecycle owner |
| `frontend/src/v2/components/AppShell/BackendStatusBanner.vue` | component | event-driven | itself, root banner and deliberate retry at lines 14-45 | exact existing presentation |
| `backend/tools/phase80_connection_latency_measurement.py` (only if a durable tool is justified) | utility | batch, file-I/O | `backend/tools/phase72_learning_measurement.py` lines 1-7, 287-360 | role and safety match |
| `docs/analysis/phase80-connection-latency-measurement.md` (only if a standalone report is needed) | config/documentation | transform | `docs/analysis/learning-scan-synthetic-measurement.md` lines 1-31 | role-match |
| `backend/endpoints/roms/media.py` (conditional, evidence-gated) | route | streaming, file-I/O, request-response | its protected owned-media delivery at lines 120-150 | exact endpoint and data-flow match |
| `backend/endpoints/roms/pc_component_resources.py` (conditional, evidence-gated) | route | streaming, file-I/O, request-response | its protected component-media delivery at lines 346-386 | exact endpoint and data-flow match |
| `docs/FRONTEND_ARCHITECTURE.md` | documentation | transform | current request lifecycle at lines 120-126 and guards at lines 156-158 | exact documentation target |
| `docs/BACKEND_ARCHITECTURE.md` | documentation | transform | owned-media responsibility at lines 875-894 and public-route description at lines 157-158 | role-match |

No new health endpoint, Pinia store, banner surface, browser harness, production configuration, or provider call belongs in this phase.

## Pattern Assignments

### `frontend/src/services/api/index.ts` (service, request-response and event-driven)

**Analog:** `frontend/src/services/api/index.ts` lines 53-166. This is the only Axios response-error event source. Extend it in place, do not import v2 state into this shared service.

**Imports and event-boundary pattern** (lines 1-6, 53-68):

```typescript
import axios from "axios";
import { default as Cookies } from "js-cookie";
import { debounce } from "lodash";
import router from "@/plugins/router";
import { ROUTES, isAuthExemptRoute } from "@/plugins/router";

api.interceptors.response.use(
  (response) => {
    inflightRequests.delete(response.config.url);
    document.dispatchEvent(new CustomEvent("backend-online"));
    if (inflightRequests.size === 0) networkQuiesced();
    return response;
  },
```

**Cancellation and evidence-classification pattern** (lines 70-113):

```typescript
inflightRequests.delete(error.config?.url);
if (inflightRequests.size === 0) networkQuiesced();

if (axios.isCancel(error)) return Promise.reject(error);

const status = error.response?.status as number | undefined;
const url: string = error.config?.url ?? "";
if (axios.isCancel(error) || error.code === "ERR_CANCELED") {
  return Promise.reject(error);
}

if (!error.response) {
  document.dispatchEvent(new CustomEvent("backend-offline"));
} else if (status !== undefined && status >= 500 && !url.includes("heartbeat")) {
  document.dispatchEvent(new CustomEvent("backend-suspect"));
} else if (status !== undefined && status >= 400 && status < 500) {
  document.dispatchEvent(new CustomEvent("backend-online"));
}
```

Phase 80 changes the response-less branch from an immediate state decision to evidence that starts or joins the coordinator's heartbeat confirmation. Keep settlement bookkeeping and cancellation returns unchanged. Keep 5xx non-heartbeat evidence separate so `/heartbeat` cannot trigger a confirmation loop.

**Authentication and CSRF branches that must remain untouched** (lines 115-164):

```typescript
if (error.response?.status === 403 &&
    typeof error.response?.data === "string" &&
    error.response.data.includes("CSRF")) {
  await refetchCSRFToken().catch(() => {});
}

if (error.response?.status === 401) {
  Cookies.remove(import.meta.env.VITE_SESSION_COOKIE_NAME || "romm_session");
  await refetchCSRFToken().catch(() => {});
  // Preserve the auth-exempt-route check and router.push({ name: ROUTES.LOGIN }).
}
return Promise.reject(error);
```

### `frontend/src/stores/heartbeat.ts` (store, request-response)

**Analog:** `frontend/src/stores/heartbeat.ts` lines 66-106. The existing Pinia store is the shared `connected` authority for the router and banner.

**State and probe-result pattern** (lines 66-101):

```typescript
export default defineStore("heartbeat", {
  state: () => ({
    value: { ...defaultHeartbeat },
    connected: true,
  }),
  actions: {
    async fetchHeartbeat(options?: { timeout?: number }): Promise<Heartbeat> {
      try {
        const response = await api.get("/heartbeat", options);
        this.value = { ...this.value, ...response.data };
        this.connected = true;
        return this.value;
      } catch (error) {
        const status = (error as { response?: { status?: number } }).response?.status;
        const nowConnected = status !== undefined && status < 500;
        if (!nowConnected && this.connected) console.error("Error fetching heartbeat: ", error);
        this.connected = nowConnected;
        return this.value;
      }
    },
  },
});
```

Preserve the endpoint-specific `options.timeout` interface and 4xx-is-alive classification. The new coordination contract needs a result that the singleton can version before committing state, or an equivalent guarded store action. Do not let ordinary Axios failure handlers call `setConnected(false)` directly.

### `frontend/src/v2/composables/useServerConnection/index.ts` (hook, event-driven and request-response)

**Analog:** `frontend/src/v2/composables/useServerConnection/index.ts` lines 19-100. This is the sole global v2 lifecycle owner.

**Singleton installation and passive event pattern** (lines 19-59):

```typescript
import { debounce } from "lodash";
import { computed, effectScope, watch } from "vue";
import storeHeartbeat from "@/v2/data/adapters/legacy/stores/heartbeat";

let installed = false;

function install() {
  const heartbeat = storeHeartbeat();
  document.addEventListener("backend-online", () => heartbeat.setConnected(true));
  document.addEventListener("backend-offline", () => heartbeat.setConnected(false));
  const confirmHealth = debounce(() => {
    void heartbeat.fetchHeartbeat({ timeout: HEARTBEAT_TIMEOUT_MS });
  }, 300);
  document.addEventListener("backend-suspect", () => confirmHealth());
}
```

Replace direct `backend-offline` mutation with one single-flight, generation-guarded confirmation entry point. All passive evidence, scheduled polls, and `retryNow()` must use that owner. One current probe and one timer may exist. Its completion must check its generation before committing, so an earlier late success cannot overwrite newer evidence.

**Application-lifetime watcher pattern, with required removal of only reconnect reload** (lines 61-82):

```typescript
effectScope(true).run(() => {
  watch(
    () => heartbeat.connected,
    (now, was) => {
      if (shouldRefreshOnReconnect(now, was)) window.location.reload();
    },
  );
});

function scheduleNext() {
  const delay = heartbeat.connected ? POLL_ONLINE_MS : POLL_OFFLINE_MS;
  setTimeout(async () => {
    await heartbeat.fetchHeartbeat({ timeout: HEARTBEAT_TIMEOUT_MS });
    scheduleNext();
  }, delay);
}
```

Retain the detached lifetime scope, online/offline cadence, bounded 5-second heartbeat timeout, and idempotent `installed` gate. Remove the recovery `window.location.reload()` behavior and replace self-rescheduling timeout ownership with a single coordinated timer. Do not alter stale-chunk reload behavior in `main.ts`.

**Public projection and deliberate retry pattern** (lines 85-100):

```typescript
export function useServerConnection() {
  const heartbeat = storeHeartbeat();
  if (!installed) {
    installed = true;
    install();
  }
  const isOffline = computed(() => !heartbeat.connected);
  function retryNow() {
    return heartbeat.fetchHeartbeat({ timeout: HEARTBEAT_TIMEOUT_MS });
  }
  return { isOffline, retryNow };
}
```

Keep this API shape for the banner. Route retry through the same coordinator, rather than adding per-component probe logic.

### `frontend/src/v2/components/AppShell/BackendStatusBanner.vue` (component, event-driven)

**Analog:** `frontend/src/v2/components/AppShell/BackendStatusBanner.vue` lines 14-45, mounted from `frontend/src/PGDP.vue` lines 16-22 and 100-109.

**Presentation-only component pattern** (lines 14-45):

```vue
<script setup lang="ts">
import { ZABtn, ZAIcon } from "@v2/lib";
import { useI18n } from "vue-i18n";
import { useServerConnection } from "@/v2/composables/useServerConnection";

defineOptions({ inheritAttrs: false });
const { t } = useI18n();
const { isOffline, retryNow } = useServerConnection();
</script>

<template>
  <Transition name="r-backend-banner">
    <div v-if="isOffline" class="r-backend-banner" role="alert">
      <span class="r-backend-banner__msg">{{ t("common.server-offline-retrying") }}</span>
      <ZABtn class="r-backend-banner__retry" @click="retryNow">
        {{ t("common.try-again") }}
      </ZABtn>
    </div>
  </Transition>
</template>
```

Retain the existing locale keys, `role="alert"`, transition, `ZABtn`, token-only styles, and intentional retry. Do not create a duplicate offline screen, toast, or poll. If no user-visible wording changes, locale files are intentionally unchanged.

**Root mounting and bootstrap-cycle boundary** (`frontend/src/PGDP.vue` lines 16-22, 100-109):

```typescript
const BackendStatusBanner = defineAsyncComponent(
  () => import("@/v2/components/AppShell/BackendStatusBanner.vue"),
);
```

```vue
<v-app id="application">
  <v-main id="main" class="no-transition"><router-view /></v-main>
  <BackendStatusBanner />
</v-app>
```

Leave this lazy root placement intact. It avoids the API-client/router bootstrap TDZ and covers both auth and main shells.

### `backend/tools/phase80_connection_latency_measurement.py` (utility, batch and file-I/O, conditional)

**Analog:** `backend/tools/phase72_learning_measurement.py` lines 1-7, 287-360. Create this file only if an auditable reusable utility is necessary after an approved Dev-only manifest. Otherwise record the manual bounded procedure and its sanitized results without inventing a runtime feature.

**Disposable-output and receipt pattern** (lines 287-360):

```python
def safe_output_dir(raw_path: str) -> Path:
    """Allow output only beneath the caller's declared temporary directory."""
    tmpdir = os.environ.get("TMPDIR")
    if not tmpdir:
        raise ValueError("TMPDIR must name the disposable job temporary directory")
    root = Path(tmpdir).resolve()
    destination = Path(raw_path).resolve()
    if destination != root and root not in destination.parents:
        raise ValueError("--output-dir must be inside TMPDIR")
    destination.mkdir(parents=True, exist_ok=True)
    return destination

result_path.write_text(
    json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
)
print(json.dumps(result, sort_keys=True))
```

Copy the explicit scope statement from lines 1-7: the result is evidence for its controlled workload, never a production benchmark or causal claim. The Phase 80 utility must accept only fixed, opaque Dev identifiers and bounded concurrency/time budgets; it must never receive cookies, bodies, absolute storage paths, production URLs, provider calls, Docker/Portainer controls, or NAS access.

**Report pattern:** `docs/analysis/learning-scan-synthetic-measurement.md` lines 1-31 uses a short declaration of fixture boundaries, command, captured fields, and non-claims. The Phase 80 report must instead record direct/proxy path, opaque media class and byte bucket, fixed concurrency, HTTP status, elapsed/TTFB where available, safe host/application observations, stop condition, and an explicit inconclusive outcome when evidence does not identify a code bottleneck.

### `backend/endpoints/roms/media.py` and `backend/endpoints/roms/pc_component_resources.py` (routes, streaming and file-I/O, conditional)

**Analogs:** parent owned media at `backend/endpoints/roms/media.py` lines 120-150; component owned media at `backend/endpoints/roms/pc_component_resources.py` lines 346-386.

**Protected delivery pattern that any evidence-backed change must preserve:**

```python
@protected_route(router.get, "/{id}/media/{media_id}/content", [Scope.ROMS_READ])
async def get_media_content(request: Request, id: int, media_id: int):
    _visible_rom(request, id)
    # Resolve only catalog media belonging to the visible ROM.
    with cast(OwnedRead, open_owned_access(
        storage_composition.owned[OwnedStorageKind.RESOURCES],
        StorageOperation.READ,
        media.owned_path,
    )) as access:
        content = access.read()
    return StreamingResponse(
        iter([content]),
        media_type=media.mime_type,
        headers={
            "Content-Disposition": f'inline; filename="{PurePosixPath(media.owned_path).name}"',
            "Content-Length": str(len(content)),
            "X-Content-Type-Options": "nosniff",
        },
    )
```

The component route follows the same read and header contract at lines 351-386, with `get_dlc_component()` before catalog resolution. Do not refactor either endpoint merely because it returns `StreamingResponse`: both currently read the complete object first. Change a route only after repeated bounded evidence identifies a code-level bottleneck, and keep scope enforcement, parent/component ownership checks, MIME, inline disposition, exact `Content-Length`, and `nosniff` intact.

### Architecture documentation (documentation, transform)

**Frontend analog and target:** `docs/FRONTEND_ARCHITECTURE.md` lines 120-126 documents startup and the Axios event lifecycle. Update this precise section with the evidence-versus-confirmation contract, single coordinator/timer ownership, no-reload recovery, and the preserved 401/403/setup boundaries. The router contract at lines 156-158 remains authoritative for auth-exempt paths and completed setup status.

**Backend analog and target:** `docs/BACKEND_ARCHITECTURE.md` lines 157-158 describes the two owned-media content routes and their parent/component ownership boundary. Add only measured environment, route classes, observations, limits, and either the narrowly evidenced remedy or the operational boundary. Do not report a Dev result as a production or proxy-topology conclusion.

## Shared Patterns

### Reachability authority

**Sources:** `frontend/src/services/api/index.ts` lines 79-113; `frontend/src/stores/heartbeat.ts` lines 80-101; `frontend/src/v2/composables/useServerConnection/index.ts` lines 41-100.  
**Apply to:** interceptor, heartbeat store, server-connection composable, banner.

Axios emits outcome evidence, cancellation is neutral, and only the coordinated heartbeat result commits global availability. The UI consumes `computed(() => !heartbeat.connected)` and retry re-enters that coordinator.

### Authentication, CSRF, setup, and router boundaries

**Sources:** `frontend/src/services/api/index.ts` lines 115-164; `frontend/src/services/api/setup.ts` lines 94-103; `frontend/src/v2/composables/useSetupRouteGuard/index.ts` lines 11-40; `frontend/src/plugins/routerNavigation.ts` lines 53-98.  
**Apply to:** all connection-path changes.

```typescript
function getStatus() {
  return api.get<SetupRecoverySnapshot>("/setup/status", { timeout: 5000 });
}

export async function resolveSetupRoute(context: SetupRouteContext) {
  if (!context.connected) return undefined;
  // Existing auth and setup route authority continues below.
}
```

Do not classify 401, 403, session expiry, or `/setup/status` timeout as offline. The route guard deliberately permits a confirmed completed setup status despite a stale heartbeat, and otherwise fails closed on unknown setup status.

### Stale Vite chunks are a separate reload path

**Source:** `frontend/src/main.ts` lines 13-42 and 65-71.  
**Apply to:** `useServerConnection` removal of reconnect reload only.

```typescript
function reloadOnceForStaleChunk(url?: string): boolean {
  const lastReload = Number(sessionStorage.getItem(CHUNK_RELOAD_KEY) ?? 0);
  if (Date.now() - lastReload < 60_000) return false;
  sessionStorage.setItem(CHUNK_RELOAD_KEY, String(Date.now()));
  if (url) window.location.assign(url);
  else window.location.reload();
  return true;
}
```

This one guarded asset-version recovery remains untouched. It is not a connection-recovery mechanism.

### Banner styling and accessibility

**Source:** `frontend/src/v2/components/AppShell/BackendStatusBanner.vue` lines 24-121.  
**Apply to:** any necessary banner adjustment.

Keep the existing semantic alert, `ZABtn`, `ZAIcon`, v2 tokens and `color-mix` styling. Do not add hex or `rgba()` literals, and do not hard-code user-facing text.

### Dev-only evidence handling

**Sources:** `backend/tools/phase72_learning_measurement.py` lines 287-360; `docs/analysis/learning-scan-synthetic-measurement.md` lines 1-31.  
**Apply to:** a durable utility or measurement report only.

Use a fixed sanitized manifest and output under `TMPDIR`; identify data only by opaque class/size buckets. Capture limits and non-claims alongside results. No test, browser automation, browser UAT, deployment action, Docker/Portainer operation, NAS access, production request, or external provider call is part of this phase's measurement path.

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| A Phase 80-specific latency tool, if needed | utility | batch, file-I/O | No existing tool measures the same authenticated Dev media plus heartbeat/setup matrix. Reuse the disposable-output and evidence-boundary patterns above, not the ZIP64 harness, which controls containers and is out of scope. |
| A Phase 80-specific latency report, if needed | documentation | transform | No exact report exists for this route matrix. Copy the concise controlled-workload and non-claim structure from the synthetic measurement report. |

## Metadata

**Analog search scope:** `frontend/src/services/api`, `frontend/src/stores`, `frontend/src/v2`, `backend/endpoints/roms`, `backend/tools`, `docs/analysis`, `docs`  
**Files scanned:** 22  
**Pattern extraction date:** 2026-12-20
