<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { onUnmounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { StorageDirectoryEntrySchema } from "@/__generated__/models/StorageDirectoryEntrySchema";
import storageApi from "@/v2/data/adapters/legacy/services/api/storage";

const props = defineProps<{
  rootId: number;
  mappingPath: string;
  disabled: boolean;
}>();
const emit = defineEmits<{ select: [path: string]; ready: [value: boolean] }>();
const { t } = useI18n();
const entries = ref<StorageDirectoryEntrySchema[]>([]);
const current = ref("");
const cursor = ref<string | null>(null);
const loading = ref(false);
const error = ref(false);
let epoch = 0;

function safe(path: string) {
  return (
    !path.includes("\\") &&
    !path.split("/").some((p) => !p || p === "." || p === "..")
  );
}
function full(path: string) {
  return [props.mappingPath, path].filter(Boolean).join("/");
}
async function browse(path: string, page?: string | null) {
  const started = ++epoch;
  loading.value = true;
  current.value = path;
  entries.value = [];
  error.value = false;
  emit("ready", false);
  try {
    const result = (await storageApi.browseRoot(props.rootId, full(path), page))
      .data;
    if (started !== epoch) return;
    const prefix = full(path);
    entries.value = result.entries.filter((entry) => {
      const expected = prefix ? `${prefix}/${entry.name}` : entry.name;
      return (
        entry.navigable &&
        !entry.name.includes("/") &&
        safe(entry.name) &&
        entry.relative_path === expected
      );
    });
    current.value = path;
    cursor.value = result.next_cursor ?? null;
    emit("ready", true);
  } catch {
    if (started === epoch) {
      entries.value = [];
      error.value = true;
    }
  } finally {
    if (started === epoch) loading.value = false;
  }
}
function select(path: string) {
  emit("select", path);
  void browse(path);
}
onUnmounted(() => {
  epoch++;
});
watch(
  () => [props.rootId, props.mappingPath],
  () => {
    current.value = "";
    void browse("");
  },
  { immediate: true },
);
</script>

<template>
  <div class="scan-folder-picker">
    <p>{{ t("scan.folder-picker-title") }}</p>
    <p v-if="loading" role="status">{{ t("scan.folder-review-loading") }}</p>
    <p v-else-if="error" role="alert">{{ t("scan.folder-picker-error") }}</p>
    <template v-if="error">
      <ZABtn :disabled="disabled" @click="browse(current)">{{
        t("scan.folder-picker-retry")
      }}</ZABtn>
    </template>
    <template v-else-if="!loading">
      <ZABtn :disabled="disabled" variant="outlined" @click="select('')">{{
        t("scan.folder-picker-root")
      }}</ZABtn>
      <ZABtn
        v-if="current"
        :disabled="disabled"
        variant="text"
        @click="select(current.split('/').slice(0, -1).join('/'))"
        >{{ t("scan.folder-picker-up") }}</ZABtn
      >
      <p v-if="!entries.length">{{ t("scan.folder-picker-empty") }}</p>
      <ul v-else>
        <li v-for="entry in entries" :key="entry.relative_path">
          <ZABtn
            :disabled="disabled"
            class="scan-folder-picker__entry"
            variant="text"
            @click="select([current, entry.name].filter(Boolean).join('/'))"
            >{{ entry.name }}</ZABtn
          >
        </li>
      </ul>
      <ZABtn
        v-if="cursor"
        :disabled="disabled"
        variant="outlined"
        @click="browse(current, cursor)"
        >{{ t("scan.folder-picker-more") }}</ZABtn
      >
    </template>
  </div>
</template>

<style scoped>
.scan-folder-picker {
  min-width: 0;
  overflow-wrap: anywhere;
}
.scan-folder-picker__entry {
  max-width: 100%;
  height: auto;
  min-height: var(--r-touch-target);
  white-space: normal;
  overflow-wrap: anywhere;
  text-align: start;
}
</style>
