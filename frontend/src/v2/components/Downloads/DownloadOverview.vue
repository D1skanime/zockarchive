<script setup lang="ts">
import {
  ZAAlert,
  ZAAvatar,
  ZABtn,
  ZACard,
  ZACollapsible,
  ZAIcon,
  ZAList,
  ZAListItem,
  ZATag,
} from "@v2/lib";
import { isAxiosError } from "axios";
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { DownloadOrderResponse } from "@/__generated__";
import { ROUTES } from "@/plugins/router";
import { formatBytes } from "@/utils";
import { useBrowserDownloadQueue } from "@/v2/composables/useBrowserDownloadQueue";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useDownloadOrdersStore } from "@/v2/stores/downloadOrders";
import {
  entryDirectory,
  entryFilename,
  gameInitials,
} from "./downloadOverviewPresentation";

type QueueOrder = DownloadOrderResponse & { platform_name?: string };
type QueueEntry = QueueOrder["entries"][number];
type Group = {
  romId: number;
  romName: string;
  platformName?: string;
  entries: { order: QueueOrder; entry: QueueEntry }[];
  entryCount: number;
  totalBytes: number;
  removable: boolean;
};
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
const retryFailures = ref<Record<string, "stale" | "failed">>({});
const dismissibleStatuses = new Set(["completed", "verified", "cancelled"]);
const nativeOutcomeUnknown = "native_browser_outcome_unknown";
const statusKeys: Record<string, string> = {
  queued: "rom.download-ready",
  active: "rom.download-handed-to-browser",
  completed: "rom.download-handed-to-browser",
  verified: "rom.download-handed-to-browser",
  cancelled: "rom.download-cancelled",
  failed: "rom.download-failed",
};
const categoryKeys: Record<string, string> = {
  main_game: "rom.pc-base-game",
  updates_patches: "rom.pc-updates",
  dlcs: "rom.category-dlc",
  expansions: "rom.download-group-expansions",
  soundtrack: "rom.soundtrack",
  manual: "rom.manual",
  artbook_extras: "rom.download-group-artbook-extras",
  unassigned: "rom.download-group-unassigned",
};
const orders = computed(
  () =>
    Object.values(ordersStore.orders).filter(
      (order) => props.romId === undefined || order.rom_id === props.romId,
    ) as QueueOrder[],
);
const entryCount = computed(() =>
  orders.value.reduce((total, order) => total + order.entries.length, 0),
);
const clearableOrders = computed(() =>
  orders.value.filter((order) =>
    order.entries.every((entry) => entry.status !== "active"),
  ),
);
const gameGroups = computed(() => {
  const groups = new Map<number, Group>();
  for (const order of orders.value) {
    const group = groups.get(order.rom_id) ?? {
      romId: order.rom_id,
      romName: order.rom_name,
      platformName: order.platform_name,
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
function statusText(entry: QueueEntry) {
  return t(
    entry.error_code === nativeOutcomeUnknown
      ? "rom.download-handed-to-browser"
      : (statusKeys[entry.status] ?? "rom.download-failed"),
  );
}
function categoryText(entry: QueueEntry) {
  return t(
    categoryKeys[entry.download_category] ?? "rom.download-group-unassigned",
  );
}
function canDismiss(entry: QueueEntry) {
  return (
    dismissibleStatuses.has(entry.status) ||
    (entry.status === "failed" && entry.error_code === nativeOutcomeUnknown)
  );
}
function canRetry(order: QueueOrder, entry: QueueEntry) {
  return (
    retryFailures.value[entry.id] !== "stale" &&
    order.mode === "standard" &&
    ["queued", "active", "failed"].includes(entry.status)
  );
}
function toggleGame(romId: number) {
  const next = new Set(expandedGames.value);
  next.has(romId) ? next.delete(romId) : next.add(romId);
  expandedGames.value = next;
}
function retryFailureText(entryId: string) {
  return t(
    retryFailures.value[entryId] === "stale"
      ? "rom.download-manifest-unavailable"
      : "rom.download-handoff-failed",
  );
}
function prepareDownloadRoute(order: QueueOrder) {
  return {
    name: ROUTES.ROM,
    params: { rom: order.rom_id },
    query: { tab: "pc-components" },
  };
}
async function retry(order: QueueOrder, entry: QueueEntry) {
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
async function confirmHistory() {
  return confirm({
    title: t("rom.download-clear-history-title"),
    body: t("rom.download-clear-history-body"),
    confirmText: t("rom.download-clear-history-confirm"),
    cancelText: t("rom.download-clear-history-keep"),
    tone: "warning",
  });
}
async function clearHistory() {
  if (
    !clearableOrders.value.length ||
    clearingHistory.value ||
    !(await confirmHistory())
  )
    return;
  clearingHistory.value = true;
  try {
    await ordersStore.clearHistory(props.romId);
  } catch (error) {
    console.error("[ZockArchive] Could not clear download history", error);
  } finally {
    clearingHistory.value = false;
  }
}
async function dismissGame(group: Group) {
  if (
    !group.removable ||
    dismissingGames.value.has(group.romId) ||
    !(await confirmHistory())
  )
    return;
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
async function dismissEntry(order: QueueOrder, entry: QueueEntry) {
  if (!canDismiss(entry) || dismissingEntries.value.has(entry.id)) return;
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
    <header class="download-overview__top">
      <div>
        <h1>{{ t("common.download") }}</h1>
        <p>{{ gameGroups.length }} · {{ entryCount }} {{ t("rom.files") }}</p>
      </div>
      <ZABtn
        v-if="clearableOrders.length"
        size="small"
        variant="text"
        :loading="clearingHistory"
        @click="clearHistory"
        >{{ t("rom.download-clear-history") }}</ZABtn
      >
    </header>
    <ZAAlert v-if="ordersStore.syncing" type="info">{{
      t("rom.download-history-loading")
    }}</ZAAlert>
    <ZAAlert v-if="ordersStore.syncError" type="warning">{{
      t("rom.download-failed-description")
    }}</ZAAlert>
    <ZAAlert v-else-if="orders.length === 0" type="info">{{
      t("rom.download-history-empty")
    }}</ZAAlert>
    <ZACard
      v-for="group in gameGroups"
      :key="group.romId"
      class="download-overview__card"
      ><div class="download-overview__card-head">
        <ZACollapsible
          :model-value="expandedGames.has(group.romId)"
          @update:model-value="toggleGame(group.romId)"
          ><template #header
            ><ZAAvatar
              size="large"
              rounded="md"
              variant="translucent"
              color="primary"
              >{{ gameInitials(group.romName) }}</ZAAvatar
            ><span class="download-overview__game"
              ><strong>{{ group.romName }}</strong
              ><span
                >{{ group.platformName }} · {{ group.entryCount }}
                {{ t("rom.files") }} ·
                <span class="download-overview__nowrap">{{
                  formatBytes(group.totalBytes)
                }}</span></span
              ></span
            ></template
          ><ZAList density="comfortable" class="download-overview__entries"
            ><ZAListItem v-for="item in group.entries" :key="item.entry.id"
              ><template #prepend
                ><ZAIcon
                  :icon="
                    item.entry.download_category === 'manual'
                      ? 'mdi-file-document-outline'
                      : item.entry.download_category === 'soundtrack'
                        ? 'mdi-music-note'
                        : 'mdi-file-outline'
                  " /></template
              ><template #title
                ><span class="download-overview__file"
                  ><span>{{ entryFilename(item.entry.destination) }}</span
                  ><ZATag
                    size="x-small"
                    :text="categoryText(item.entry)" /></span></template
              ><template #subtitle
                ><span
                  >{{ entryDirectory(item.entry.destination) }} ·
                  <span class="download-overview__nowrap">{{
                    formatBytes(item.entry.expected_bytes)
                  }}</span></span
                ><span class="download-overview__state"
                  ><ZAIcon size="x-small" icon="mdi-information-outline" />{{
                    statusText(item.entry)
                  }}</span
                ></template
              ><template #append
                ><span class="download-overview__actions"
                  ><ZABtn
                    v-if="canRetry(item.order, item.entry)"
                    icon="mdi-download"
                    size="small"
                    variant="text"
                    :tooltip="t('rom.download-start')"
                    :aria-label="t('rom.download-start')"
                    :loading="retrying.has(item.entry.id)"
                    @click="retry(item.order, item.entry)" /><ZABtn
                    v-if="canDismiss(item.entry)"
                    icon="mdi-delete-outline"
                    size="small"
                    variant="text"
                    :tooltip="t('rom.download-remove-entry')"
                    :aria-label="t('rom.download-remove-entry')"
                    :loading="dismissingEntries.has(item.entry.id)"
                    @click="
                      dismissEntry(item.order, item.entry)
                    " /></span></template
              ><ZAAlert v-if="retryFailures[item.entry.id]" type="warning"
                >{{ retryFailureText(item.entry.id) }}
                <ZABtn
                  v-if="retryFailures[item.entry.id] === 'stale'"
                  size="small"
                  :to="prepareDownloadRoute(item.order)"
                  >{{ t("rom.download-prepare-again") }}</ZABtn
                ></ZAAlert
              ></ZAListItem
            ></ZAList
          ></ZACollapsible
        ><ZABtn
          v-if="group.removable"
          icon="mdi-delete-outline"
          size="small"
          variant="text"
          :tooltip="t('rom.download-remove-all')"
          :aria-label="t('rom.download-remove-all')"
          :loading="dismissingGames.has(group.romId)"
          @click="dismissGame(group)"
        /></div
    ></ZACard>
  </section>
</template>

<style scoped>
.download-overview {
  display: grid;
  gap: var(--r-space-4);
  width: min(100%, 1080px);
  margin-inline: auto;
}
.download-overview__top,
.download-overview__card-head,
.download-overview__file,
.download-overview__actions,
.download-overview__state {
  display: flex;
  align-items: center;
  gap: var(--r-space-2);
}
.download-overview__top {
  justify-content: space-between;
  flex-wrap: wrap;
}
.download-overview__top h1 {
  margin: 0;
  font-size: var(--r-font-size-xl);
}
.download-overview__top p,
.download-overview__game > span,
.download-overview__state {
  color: var(--r-color-fg-muted);
  font-size: var(--r-font-size-sm);
}
.download-overview__top p {
  margin: var(--r-space-1) 0 0;
}
.download-overview__card-head {
  align-items: flex-start;
  padding: var(--r-space-2);
}
.download-overview__card-head > :first-child {
  flex: 1;
  min-width: 0;
}
.download-overview__game {
  display: grid;
  min-width: 0;
  text-align: left;
  gap: var(--r-space-1);
}
.download-overview__game > strong,
.download-overview__file > span {
  overflow-wrap: anywhere;
}
.download-overview__entries {
  margin: 0;
  border-top: 1px solid var(--r-color-panel-border);
}
.download-overview__file {
  flex-wrap: wrap;
}
.download-overview__state {
  margin-top: var(--r-space-1);
}
.download-overview__actions {
  flex-shrink: 0;
}
.download-overview__nowrap {
  white-space: nowrap;
}
html[data-bp~="xs"] .download-overview__card-head {
  padding: var(--r-space-1);
}
html[data-bp~="xs"] .download-overview__file {
  align-items: flex-start;
}
html[data-bp~="xs"] .download-overview__actions {
  align-self: flex-start;
}
</style>
