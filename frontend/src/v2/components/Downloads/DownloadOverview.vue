<script setup lang="ts">
import { ZAAlert, ZABtn, ZAProgressLinear, ZATag } from "@v2/lib";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { formatBytes } from "@/utils";
import { useBrowserDownloadQueue } from "@/v2/composables/useBrowserDownloadQueue";
import { useDownloadOrdersStore } from "@/v2/stores/downloadOrders";

const props = defineProps<{ romId?: number }>();
const { t } = useI18n();
const ordersStore = useDownloadOrdersStore();
const queue = useBrowserDownloadQueue();

const orders = computed(() =>
  Object.values(ordersStore.orders).filter(
    (order) => props.romId === undefined || order.rom_id === props.romId,
  ),
);

function stateText(status: string) {
  return t(`rom.download-${status}`);
}

function completedBytes(order: (typeof orders.value)[number]) {
  return order.entries.reduce((total, entry) => total + entry.durable_bytes, 0);
}

function totalBytes(order: (typeof orders.value)[number]) {
  return order.entries.reduce(
    (total, entry) => total + entry.expected_bytes,
    0,
  );
}

function progress(order: (typeof orders.value)[number]) {
  const total = totalBytes(order);
  return total === 0 ? 0 : (completedBytes(order) / total) * 100;
}

function entryCount(order: (typeof orders.value)[number], status: string) {
  return order.entries.filter((entry) => entry.status === status).length;
}

async function retry(
  order: (typeof orders.value)[number],
  entry: (typeof orders.value)[number]["entries"][number],
) {
  try {
    await queue.retryOrderEntry(order, entry);
  } catch (error) {
    console.error(error);
  }
}
</script>

<template>
  <section class="download-overview">
    <ZAAlert v-if="ordersStore.syncing" type="info">
      {{ t("rom.download-state-downloading") }}
    </ZAAlert>
    <ZAAlert v-else-if="orders.length === 0" type="info">
      {{ t("rom.download-no-complete-set") }}
    </ZAAlert>
    <article
      v-for="order in orders"
      :key="order.id"
      class="download-overview__order"
    >
      <div class="d-flex align-center justify-space-between ga-2">
        <strong>{{ t("rom.game-downloads") }}</strong>
        <ZATag :text="stateText(order.status)" />
      </div>
      <p>
        {{ formatBytes(completedBytes(order)) }} /
        {{ formatBytes(totalBytes(order)) }}
      </p>
      <ZAProgressLinear :model-value="progress(order)" />
      <p>
        {{
          t("rom.files-selected-of", {
            selected:
              entryCount(order, "completed") + entryCount(order, "verified"),
            total: order.entries.length,
          })
        }}
      </p>
      <p v-if="order.mode === 'standard'">
        {{ t("rom.download-standard-description") }}
      </p>
      <p v-else>{{ t("rom.download-enhanced-description") }}</p>
      <ul class="download-overview__entries">
        <li
          v-for="entry in order.entries"
          :key="entry.id"
          class="d-flex align-center ga-2"
        >
          <ZATag :text="stateText(entry.status)" />
          <span
            >{{ formatBytes(entry.durable_bytes) }} /
            {{ formatBytes(entry.expected_bytes) }}</span
          >
          <ZABtn
            v-if="entry.status === 'failed' || entry.status === 'queued'"
            size="small"
            variant="text"
            @click="retry(order, entry)"
            >{{ t("rom.download-resume") }}</ZABtn
          >
        </li>
      </ul>
    </article>
  </section>
</template>

<style scoped>
.download-overview {
  display: grid;
  gap: var(--r-space-4);
}
.download-overview__order {
  display: grid;
  gap: var(--r-space-2);
  padding: var(--r-space-4);
  border: 1px solid var(--r-color-panel-border);
  border-radius: var(--r-radius-card);
  background: var(--r-color-panel);
}
.download-overview__order p {
  margin: 0;
}
.download-overview__entries {
  display: grid;
  gap: var(--r-space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
</style>
