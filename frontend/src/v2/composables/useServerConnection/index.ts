// useServerConnection — single orchestrator for backend reachability in v2.
//
// Axios request outcomes are evidence, while this composable owns the only
// coordinated heartbeat that can commit global availability. A generation
// invalidates late probes after newer evidence, preserving SPA state on recovery.
//
// `install()` runs once for the app's lifetime (idempotent). The banner calls
// `useServerConnection()` in its <script setup>, which both returns the
// reactive `isOffline` flag and triggers the install.
import { computed, effectScope, watch } from "vue";
import storeAuth from "@/stores/auth";
import storeConfig from "@/stores/config";
import storeHeartbeat from "@/v2/data/adapters/legacy/stores/heartbeat";

// While online, probe only occasionally — a network blip shouldn't rush to
// flag the backend as down. Passive interceptor events still flip us offline
// the instant a real request fails, so this slow poll is just a safety net.
const POLL_ONLINE_MS = 5 * 60_000;
// Once offline, poll quickly so recovery is picked up promptly.
const POLL_OFFLINE_MS = 5_000;
const HEARTBEAT_TIMEOUT_MS = 5_000;
const FAILURE_CONFIRMATIONS = 2;

let installed = false;

export function shouldRefreshOnReconnect(
  now: boolean,
  was: boolean | undefined,
): boolean {
  return now && was === false;
}

function install() {
  const heartbeat = storeHeartbeat();
  const auth = storeAuth();
  const config = storeConfig();
  let timer: ReturnType<typeof setTimeout> | undefined;
  let generation = 0;
  let confirmedFailures = 0;
  let confirmedOffline = false;
  let currentProbe: { generation: number; promise: Promise<void> } | undefined;
  let recoveryRefresh: Promise<void> | undefined;

  function scheduleNext(
    delay = heartbeat.connected ? POLL_ONLINE_MS : POLL_OFFLINE_MS,
  ) {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      timer = undefined;
      void probe();
    }, delay);
  }

  function refreshAfterConfirmedRecovery() {
    if (recoveryRefresh) return recoveryRefresh;

    // Store refreshes retain the current SPA tree. The API interceptor keeps
    // session expiry and setup routing authoritative if either request reveals
    // a changed server state.
    const refresh = Promise.allSettled([
      config.fetchConfig(),
      auth.fetchCurrentUser(),
    ]).then(() => undefined);
    recoveryRefresh = refresh;
    void refresh.finally(() => {
      if (recoveryRefresh === refresh) recoveryRefresh = undefined;
    });
    return refresh;
  }

  function handleOnlineEvidence() {
    // A late parallel response is useful evidence while connected, but it may
    // not clear a confirmed outage. Only the heartbeat can confirm recovery
    // and trigger the one-time store refresh below.
    if (confirmedOffline) {
      void probe();
      return;
    }

    confirmedFailures = 0;
    heartbeat.setConnected(true);
    scheduleNext();
  }

  function probe(): Promise<void> {
    if (currentProbe) return currentProbe.promise;

    const probeGeneration = ++generation;
    const run = heartbeat
      .fetchHeartbeat({
        timeout: HEARTBEAT_TIMEOUT_MS,
        commitConnected: false,
      })
      .then(({ connected }) => {
        if (probeGeneration !== generation) return;

        if (connected) {
          const recovered = confirmedOffline;
          confirmedFailures = 0;
          confirmedOffline = false;
          heartbeat.setConnected(true);
          scheduleNext(POLL_ONLINE_MS);
          if (recovered) void refreshAfterConfirmedRecovery();
          return;
        }

        confirmedFailures = Math.min(
          confirmedFailures + 1,
          FAILURE_CONFIRMATIONS,
        );
        if (confirmedFailures === FAILURE_CONFIRMATIONS) {
          confirmedOffline = true;
          heartbeat.setConnected(false);
        }
        scheduleNext(POLL_OFFLINE_MS);
      })
      .finally(() => {
        if (currentProbe?.generation === probeGeneration)
          currentProbe = undefined;
      });

    currentProbe = { generation: probeGeneration, promise: run };
    return run;
  }

  document.addEventListener("backend-online", handleOnlineEvidence);
  document.addEventListener("backend-suspect", () => void probe());

  // Keep the app-lifetime owner responsive to legacy startup and setup probes.
  // The detached scope survives the banner mounting lifecycle.
  effectScope(true).run(() => {
    watch(
      () => heartbeat.connected,
      () => scheduleNext(),
    );
  });

  scheduleNext();

  return probe;
}

let retry: (() => Promise<void>) | undefined;

export function useServerConnection() {
  const heartbeat = storeHeartbeat();

  if (!installed) {
    installed = true;
    retry = install();
  }

  const isOffline = computed(() => !heartbeat.connected);

  /** Force an immediate reachability re-check (e.g. the notice's Retry). */
  function retryNow() {
    return retry?.() ?? Promise.resolve();
  }

  return { isOffline, retryNow };
}
