<script setup lang="ts">
import { ZAAlert, ZABtn, ZATag } from "@v2/lib";
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import { formatBytes } from "@/utils";
import { useBrowserDownloadQueue } from "@/v2/composables/useBrowserDownloadQueue";
import { useDownloadOrdersStore } from "@/v2/stores/downloadOrders";

const props = defineProps<{ romId?: number }>();
const { t } = useI18n();
const ordersStore = useDownloadOrdersStore();
const queue = useBrowserDownloadQueue();
const retrying = ref(new Set<string>());

const orders = computed(() =>
  Object.values(ordersStore.orders).filter(
    (order) => props.romId === undefined || order.rom_id === props.romId,
  ),
);

function statusText(
  order: (typeof orders.value)[number],
  entry: (typeof orders.value)[number]["entries"][number],
) {
  if (order.mode === "enhanced") return t("rom.download-enhanced-dormant");
  if (entry.error_code === "native_browser_outcome_unknown") {
    return t("rom.download-handed-to-browser");
  }
  if (entry.error_code === "stale_order_claim") return t("rom.download-stale");
  if (entry.observed_bytes > 0) return t("rom.download-served");
  if (entry.status === "active") return t("rom.download-handed-to-browser");
  return t(`rom.download-${entry.status}`);
}

function orderStatusText(order: (typeof orders.value)[number]) {
  if (order.mode === "enhanced") return t("rom.download-enhanced-dormant");
  if (order.status === "stale") return t("rom.download-stale");
  if (order.status === "cancelled") return t("rom.download-cancelled");
  if (order.status === "failed") return t("rom.download-failed");
  return t("rom.download-handed-to-browser");
}

function canRetry(order: (typeof orders.value)[number], status: string) {
  return (
    order.mode === "standard" && ["queued", "active", "failed"].includes(status)
  );
}

async function retry(
  order: (typeof orders.value)[number],
  entry: (typeof orders.value)[number]["entries"][number],
) {
  if (retrying.value.has(entry.id)) return;
  retrying.value = new Set([...retrying.value, entry.id]);
  try {
    await queue.retryOrderEntry(order, entry);
  } catch (error) {
    console.error("[ZockArchive] Could not retry native download", error);
  } finally {
    const pending = new Set(retrying.value);
    pending.delete(entry.id);
    retrying.value = pending;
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
    <article
      v-for="order in orders"
      :key="order.id"
      class="download-overview__order"
    >
      <div class="download-overview__heading">
        <strong>{{ order.rom_name }}</strong>
        <ZATag :text="orderStatusText(order)" />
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
          <ZABtn
            v-if="canRetry(order, entry.status)"
            class="download-overview__retry"
            size="small"
            :loading="retrying.has(entry.id)"
            @click="retry(order, entry)"
          >
            {{ t("rom.download-start") }}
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
html[data-bp~="xs"] .download-overview__retry {
  flex-basis: 100%;
}
</style>
