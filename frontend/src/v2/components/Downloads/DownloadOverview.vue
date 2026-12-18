<script setup lang="ts">
import { ZAAlert, ZABtn, ZATag } from "@v2/lib";
import { isAxiosError } from "axios";
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import { ROUTES } from "@/plugins/router";
import { formatBytes } from "@/utils";
import { useBrowserDownloadQueue } from "@/v2/composables/useBrowserDownloadQueue";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useDownloadOrdersStore } from "@/v2/stores/downloadOrders";

const props = defineProps<{ romId?: number }>();
const { t } = useI18n();
const ordersStore = useDownloadOrdersStore();
const queue = useBrowserDownloadQueue();
const confirm = useConfirm();
const retrying = ref(new Set<string>());
const clearingHistory = ref(false);
const dismissingEntries = ref(new Set<string>());
type RetryFailure = "stale" | "failed";
const retryFailures = ref<Record<string, RetryFailure>>({});
const dismissibleEntryStatuses = new Set([
  "completed",
  "verified",
  "cancelled",
]);
const nativeBrowserOutcomeUnknown = "native_browser_outcome_unknown";

const orders = computed(() =>
  Object.values(ordersStore.orders).filter(
    (order) => props.romId === undefined || order.rom_id === props.romId,
  ),
);
const clearableOrders = computed(() =>
  orders.value.filter((order) =>
    order.entries.every((entry) => entry.status !== "active"),
  ),
);

function statusText(
  order: (typeof orders.value)[number],
  entry: (typeof orders.value)[number]["entries"][number],
) {
  const retryFailure = retryFailures.value[entry.id];
  if (retryFailure === "stale") return t("rom.download-stale");
  if (retryFailure === "failed") return t("rom.download-failed");
  if (order.mode === "enhanced") return t("rom.download-enhanced-dormant");
  if (entry.error_code === "native_browser_outcome_unknown") {
    return t("rom.download-handed-to-browser");
  }
  if (entry.error_code === "stale_order_claim") return t("rom.download-stale");
  if (entry.observed_bytes > 0) return t("rom.download-served");
  if (entry.status === "active") return t("rom.download-handed-to-browser");
  return t(`rom.download-${entry.status}`);
}

function retryFailureText(entryId: string) {
  return retryFailures.value[entryId] === "stale"
    ? t("rom.download-manifest-unavailable")
    : t("rom.download-handoff-failed");
}

function canRetry(
  order: (typeof orders.value)[number],
  status: string,
  entryId: string,
) {
  return (
    retryFailures.value[entryId] !== "stale" &&
    order.mode === "standard" &&
    ["queued", "active", "failed"].includes(status)
  );
}

function prepareDownloadRoute(order: (typeof orders.value)[number]) {
  return {
    name: ROUTES.ROM,
    params: { rom: order.rom_id },
    query: { tab: "pc-components" },
  };
}

async function retry(
  order: (typeof orders.value)[number],
  entry: (typeof orders.value)[number]["entries"][number],
) {
  if (retrying.value.has(entry.id)) return;
  const failures = { ...retryFailures.value };
  delete failures[entry.id];
  retryFailures.value = failures;
  retrying.value = new Set([...retrying.value, entry.id]);
  try {
    await queue.retryOrderEntry(order, entry);
  } catch (error) {
    console.error("[ZockArchive] Could not retry native download", error);
    retryFailures.value = {
      ...retryFailures.value,
      [entry.id]:
        isAxiosError(error) && [409, 410].includes(error.response?.status ?? 0)
          ? "stale"
          : "failed",
    };
  } finally {
    const pending = new Set(retrying.value);
    pending.delete(entry.id);
    retrying.value = pending;
  }
}

async function clearHistory() {
  if (!clearableOrders.value.length || clearingHistory.value) return;
  const accepted = await confirm({
    title: t("rom.download-clear-history-title"),
    body: t("rom.download-clear-history-body"),
    confirmText: t("rom.download-clear-history-confirm"),
    cancelText: t("rom.download-clear-history-keep"),
    tone: "warning",
  });
  if (!accepted) return;
  clearingHistory.value = true;
  try {
    await ordersStore.clearHistory(props.romId);
  } catch (error) {
    console.error("[ZockArchive] Could not clear download history", error);
  } finally {
    clearingHistory.value = false;
  }
}

function canDismissEntry(
  entry: (typeof orders.value)[number]["entries"][number],
) {
  return (
    dismissibleEntryStatuses.has(entry.status) ||
    (entry.status === "failed" &&
      entry.error_code === nativeBrowserOutcomeUnknown)
  );
}

async function dismissEntry(
  order: (typeof orders.value)[number],
  entry: (typeof orders.value)[number]["entries"][number],
) {
  if (!canDismissEntry(entry) || dismissingEntries.value.has(entry.id)) return;
  const accepted = await confirm({
    title: t("rom.download-remove-entry"),
    confirmText: t("rom.download-remove-entry"),
    cancelText: t("common.cancel"),
    tone: "warning",
  });
  if (!accepted) return;
  dismissingEntries.value = new Set([...dismissingEntries.value, entry.id]);
  try {
    await ordersStore.dismissEntry(order.id, entry.id);
  } catch (error) {
    console.error(
      "[ZockArchive] Could not dismiss download history entry",
      error,
    );
  } finally {
    const pending = new Set(dismissingEntries.value);
    pending.delete(entry.id);
    dismissingEntries.value = pending;
  }
}
</script>

<template>
  <section class="download-overview">
    <ZAAlert v-if="ordersStore.syncing" type="info">
      {{ t("rom.download-state-downloading") }}
    </ZAAlert>
    <ZAAlert v-if="ordersStore.syncError" type="warning">
      {{ t("rom.download-failed-description") }}
    </ZAAlert>
    <ZAAlert v-else-if="orders.length === 0" type="info">
      {{ t("rom.download-no-complete-set") }}
    </ZAAlert>
    <ZABtn
      v-if="clearableOrders.length"
      class="download-overview__clear"
      size="small"
      variant="outlined"
      :loading="clearingHistory"
      @click="clearHistory"
    >
      {{ t("rom.download-clear-history") }}
    </ZABtn>
    <article
      v-for="order in orders"
      :key="order.id"
      class="download-overview__order"
    >
      <div class="download-overview__heading">
        <strong>{{ order.rom_name }}</strong>
      </div>
      <ZAAlert v-if="order.mode === 'standard'" type="info">
        {{ t("rom.download-standard-description") }}
      </ZAAlert>
      <ul class="download-overview__entries">
        <li
          v-for="entry in order.entries"
          :key="entry.id"
          class="download-overview__entry"
        >
          <div class="download-overview__entry-main">
            <span class="download-overview__destination">{{
              entry.destination
            }}</span>
            <span>{{ formatBytes(entry.expected_bytes) }}</span>
          </div>
          <div class="download-overview__entry-status">
            <ZATag :text="statusText(order, entry)" />
            <span v-if="entry.observed_bytes > 0">
              {{ t("rom.download-served") }}:
              {{ formatBytes(entry.observed_bytes) }}
            </span>
            <span v-if="entry.error_code === 'stale_order_claim'">
              {{ t("rom.download-stale") }}
            </span>
          </div>
          <ZAAlert
            v-if="retryFailures[entry.id]"
            class="download-overview__retry-error"
            type="warning"
          >
            {{ retryFailureText(entry.id) }}
            <ZABtn
              v-if="retryFailures[entry.id] === 'stale'"
              size="small"
              :to="prepareDownloadRoute(order)"
            >
              {{ t("rom.download-prepare-again") }}
            </ZABtn>
          </ZAAlert>
          <ZABtn
            v-if="canRetry(order, entry.status, entry.id)"
            class="download-overview__retry"
            size="small"
            :loading="retrying.has(entry.id)"
            @click="retry(order, entry)"
          >
            {{ t("rom.download-start") }}
          </ZABtn>
          <ZABtn
            v-if="canDismissEntry(entry)"
            class="download-overview__dismiss"
            size="small"
            variant="text"
            :loading="dismissingEntries.has(entry.id)"
            @click="dismissEntry(order, entry)"
          >
            {{ t("rom.download-remove-entry") }}
          </ZABtn>
        </li>
      </ul>
    </article>
  </section>
</template>

<style scoped>
.download-overview {
  display: grid;
  gap: var(--r-space-4);
  min-width: 0;
}
.download-overview__order {
  display: grid;
  gap: var(--r-space-3);
  min-width: 0;
  padding: var(--r-space-4);
  border: 1px solid var(--r-color-panel-border);
  border-radius: var(--r-radius-card);
  background: var(--r-color-panel);
}
.download-overview__heading,
.download-overview__entry,
.download-overview__entry-main,
.download-overview__entry-status {
  display: flex;
  min-width: 0;
  gap: var(--r-space-2);
}
.download-overview__heading,
.download-overview__entry-main {
  align-items: center;
  justify-content: space-between;
}
.download-overview__entries {
  display: grid;
  gap: var(--r-space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
.download-overview__entry {
  align-items: center;
  flex-wrap: wrap;
  padding-block: var(--r-space-2);
  border-block-start: 1px solid var(--r-color-panel-border);
}
.download-overview__entry-main {
  flex: 1 1 18rem;
}
.download-overview__entry-status {
  flex: 1 1 14rem;
  flex-wrap: wrap;
  align-items: center;
}
.download-overview__destination {
  min-width: 0;
  overflow-wrap: anywhere;
}
.download-overview__retry {
  flex: 0 0 auto;
}
.download-overview__dismiss {
  flex: 0 0 auto;
}
.download-overview__clear {
  justify-self: start;
}
html[data-bp~="xs"] .download-overview__order {
  padding: var(--r-space-3);
}
html[data-bp~="xs"] .download-overview__heading,
html[data-bp~="xs"] .download-overview__entry-main {
  align-items: flex-start;
  flex-direction: column;
}
html[data-bp~="xs"] .download-overview__entry-main,
html[data-bp~="xs"] .download-overview__entry-status,
html[data-bp~="xs"] .download-overview__retry,
html[data-bp~="xs"] .download-overview__dismiss {
  flex-basis: 100%;
}
html[data-bp~="xs"] .download-overview__clear {
  justify-self: stretch;
}
</style>
