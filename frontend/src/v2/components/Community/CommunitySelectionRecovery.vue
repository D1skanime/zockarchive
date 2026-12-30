<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { EditorialSelectionRecoveryItem } from "@/__generated__";
import { configApi } from "@/services/api/config";
import { useConfirm } from "@/v2/composables/useConfirm";

const { t } = useI18n();
const confirm = useConfirm();
const entries = ref<EditorialSelectionRecoveryItem[]>([]);
const failed = ref(false);
const busy = ref(false);
const root = "/metadata-catalog/curation/selections/recovery";
const targetKeys: Record<string, string> = {
  catalog: "community.catalog",
  contribution: "community.contributions",
  conflict: "community.conflicts",
};

async function load() {
  try {
    entries.value = (
      await configApi.get<EditorialSelectionRecoveryItem[]>(root)
    ).data;
    failed.value = false;
  } catch {
    failed.value = true;
  }
}

async function discard(entry: EditorialSelectionRecoveryItem) {
  if (
    !(await confirm({
      title: t("community.selection-reset"),
      body: t("community.selection-discard-confirm"),
      tone: "warning",
    }))
  )
    return;
  busy.value = true;
  try {
    await configApi.delete(`${root}/${entry.id}`);
    await load();
  } catch {
    failed.value = true;
  } finally {
    busy.value = false;
  }
}

onMounted(() => void load());
</script>

<template>
  <div class="d-flex flex-column ga-2">
    <p>{{ t("community.selection-recovery") }}</p>
    <ZAAlert v-if="failed" type="error">{{
      t("intelligence.load-error")
    }}</ZAAlert>
    <div
      v-for="entry in entries"
      :key="entry.id"
      class="d-flex flex-wrap align-center ga-2"
    >
      <span
        >{{ entry.namespace }} ·
        {{ t(targetKeys[entry.target] ?? "community.catalog") }} ·
        {{ entry.selected_count }} · {{ entry.id.slice(0, 8) }}</span
      >
      <span v-if="entry.state === 'expired'">{{
        t("community.selection-cleaning")
      }}</span>
      <ZABtn v-else variant="text" :loading="busy" @click="discard(entry)">{{
        t("community.selection-reset")
      }}</ZABtn>
    </div>
    <ZABtn variant="text" :loading="busy" @click="load">{{
      t("common.refresh")
    }}</ZABtn>
  </div>
</template>
