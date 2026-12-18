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
const dismissingGames = ref(new Set<number>());
const expandedGames = ref(new Set<number>());
type RetryFailure = "stale" | "failed";
const retryFailures = ref<Record<string, RetryFailure>>({});
const dismissibleEntryStatuses = new Set([
  "completed",
  "verified",
  "cancelled",
]);
const nativeBrowserOutcomeUnknown = "native_browser_outcome_unknown";
const STATUS_KEYS: Record<string, string> = {
  queued: "rom.download-ready",
  active: "rom.download-handed-to-browser",
  completed: "rom.download-handed-to-browser",
  verified: "rom.download-handed-to-browser",
  cancelled: "rom.download-cancelled",
  failed: "rom.download-failed",
};
const CATEGORY_KEYS: Record<string, string> = {
  main_game: "rom.pc-base-game",
  updates_patches: "rom.pc-updates",
  dlcs: "rom.category-dlc",
  expansions: "rom.download-group-expansions",
  soundtrack: "rom.soundtrack",
  manual: "rom.manual",
  artbook_extras: "rom.download-group-artbook-extras",
  unassigned: "rom.download-group-unassigned",
};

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

const gameGroups = computed(() => {
  const groups = new Map<
    number,
    {
      romId: number;
      romName: string;
      entries: {
        order: (typeof orders.value)[number];
        entry: (typeof orders.value)[number]["entries"][number];
      }[];
      entryCount: number;
      totalBytes: number;
      removable: boolean;
    }
  >();
  for (const order of orders.value) {
    const group = groups.get(order.rom_id) ?? {
      romId: order.rom_id,
      romName: order.rom_name,
      entries: [],
      entryCount: 0,
      totalBytes: 0,
      removable: true,
    };
    group.entries.push(...order.entries.map((entry) => ({ order, entry })));
    group.entryCount += order.entries.length;
    group.totalBytes += order.entries.reduce(
      (total, entry) => total + entry.expected_bytes,
      0,
    );
    group.removable &&= order.entries.every(
      (entry) => entry.status !== "active",
    );
    groups.set(order.rom_id, group);
  }
  return [...groups.values()];
});

function statusText(entry: (typeof orders.value)[number]["entries"][number]) {
  if (entry.error_code === "native_browser_outcome_unknown") {
    return t("rom.download-handed-to-browser");
  }
  return t(STATUS_KEYS[entry.status] ?? "rom.download-failed");
}

function categoryText(entry: (typeof orders.value)[number]["entries"][number]) {
  return t(
    CATEGORY_KEYS[entry.download_category] ?? "rom.download-group-unassigned",
  );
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

function gameIsExpanded(romId: number) {
  return expandedGames.value.has(romId);
}

function toggleGame(romId: number) {
  const next = new Set(expandedGames.value);
  if (next.has(romId)) next.delete(romId);
  else next.add(romId);
  expandedGames.value = next;
}

async function dismissGame(group: (typeof gameGroups.value)[number]) {
  if (!group.removable || dismissingGames.value.has(group.romId)) return;
  const accepted = await confirm({
    title: t("rom.download-clear-history-title"),
    body: t("rom.download-clear-history-body"),
    confirmText: t("rom.download-clear-history-confirm"),
    cancelText: t("rom.download-clear-history-keep"),
    tone: "warning",
  });
  if (!accepted) return;
  dismissingGames.value = new Set([...dismissingGames.value, group.romId]);
  try {
    await ordersStore.dismissGameHistory(group.romId);
  } catch (error) {
    console.error(
      "[ZockArchive] Could not dismiss game download history",
      error,
    );
  } finally {
    const pending = new Set(dismissingGames.value);
    pending.delete(group.romId);
    dismissingGames.value = pending;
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
      {{ t("rom.download-history-loading") }}
    </ZAAlert>
    <ZAAlert v-if="ordersStore.syncError" type="warning">
      {{ t("rom.download-failed-description") }}
    </ZAAlert>
    <ZAAlert v-else-if="orders.length === 0" type="info">
      {{ t("rom.download-history-empty") }}
    </ZAAlert>
    <ZABtn
      v-if="clearableOrders.length"
      class="download-overview__clear"
      size="small"
      variant="text"
      :loading="clearingHistory"
      @click="clearHistory"
    >
      {{ t("rom.download-clear-history") }}
    </ZABtn>
    <article
      v-for="group in gameGroups"
      :key="group.romId"
      class="download-overview__order"
    >
      <div class="download-overview__heading">
        <ZABtn
          variant="text"
          :aria-expanded="gameIsExpanded(group.romId)"
          :append-icon="
            gameIsExpanded(group.romId) ? 'mdi-chevron-up' : 'mdi-chevron-down'
          "
          @click="toggleGame(group.romId)"
        >
          {{ group.romName }}
        </ZABtn>
        <span class="download-overview__summary">
          <span>{{ group.entryCount }} {{ t("rom.files") }} ·</span>
          <span class="download-overview__size">{{
            formatBytes(group.totalBytes)
          }}</span>
        </span>
        <ZABtn
          v-if="group.removable"
          size="small"
          variant="text"
          icon="mdi-delete-outline"
          :tooltip="t('rom.download-remove-all')"
          :aria-label="t('rom.download-remove-all')"
          :loading="dismissingGames.has(group.romId)"
          @click="dismissGame(group)"
        />
      </div>
      <ul v-if="gameIsExpanded(group.romId)" class="download-overview__entries">
        <li
          v-for="item in group.entries"
          :key="item.entry.id"
          class="download-overview__entry"
        >
          <div class="download-overview__entry-main">
            <span class="download-overview__destination">{{
              item.entry.destination
            }}</span>
            <span>{{ formatBytes(item.entry.expected_bytes) }}</span>
          </div>
          <div class="download-overview__entry-status">
            <ZATag :text="categoryText(item.entry)" />
            <ZATag :text="statusText(item.entry)" />
          </div>
          <ZAAlert
            v-if="retryFailures[item.entry.id]"
            class="download-overview__retry-error"
            type="warning"
          >
            {{ retryFailureText(item.entry.id) }}
            <ZABtn
              v-if="retryFailures[item.entry.id] === 'stale'"
              size="small"
              :to="prepareDownloadRoute(item.order)"
            >
              {{ t("rom.download-prepare-again") }}
            </ZABtn>
          </ZAAlert>
          <ZABtn
            v-if="canRetry(item.order, item.entry.status, item.entry.id)"
            class="download-overview__retry"
            size="small"
            :loading="retrying.has(item.entry.id)"
            @click="retry(item.order, item.entry)"
          >
            {{ t("rom.download-start") }}
          </ZABtn>
          <ZABtn
            v-if="canDismissEntry(item.entry)"
            class="download-overview__dismiss"
            size="small"
            variant="text"
            :loading="dismissingEntries.has(item.entry.id)"
            @click="dismissEntry(item.order, item.entry)"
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
.download-overview__size {
  white-space: nowrap;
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
