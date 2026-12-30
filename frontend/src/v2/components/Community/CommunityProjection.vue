<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { storeToRefs } from "pinia";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { configApi } from "@/services/api/config";
import storeAuth from "@/v2/data/adapters/legacy/stores/auth";

const props = defineProps<{
  namespace: string;
  path: string;
  label: string;
  generationId?: number;
}>();
const emit = defineEmits<{ ready: [] }>();
const { t } = useI18n();
const { scopes } = storeToRefs(storeAuth());
const state = ref("");
const loading = ref(false);
const error = ref(false);
async function load() {
  loading.value = true;
  error.value = false;
  try {
    state.value = (
      await configApi.get<{ state: string }>(props.path, {
        params: {
          namespace: props.namespace,
          generation_id: props.generationId,
        },
      })
    ).data.state;
    if (state.value === "ready") emit("ready");
  } catch {
    error.value = true;
  } finally {
    loading.value = false;
  }
}
async function prepare() {
  loading.value = true;
  error.value = false;
  try {
    state.value = (
      await configApi.post<{ state: string }>(props.path, null, {
        params: {
          namespace: props.namespace,
          generation_id: props.generationId,
        },
      })
    ).data.state;
    if (state.value === "ready") emit("ready");
  } catch {
    error.value = true;
  } finally {
    loading.value = false;
  }
}
watch(
  () => [props.namespace, props.path, props.generationId],
  () => void load(),
  { immediate: true },
);
</script>

<template>
  <div
    v-if="state && state !== 'ready'"
    class="d-flex flex-wrap ga-2 align-center"
  >
    <span
      >{{ label }} ·
      {{
        state === "queued" || state === "running"
          ? t("common.loading")
          : t("intelligence.unavailable")
      }}</span
    >
    <ZABtn
      v-if="
        scopes.includes('users.write') &&
        state !== 'queued' &&
        state !== 'running'
      "
      size="small"
      :loading="loading"
      @click="prepare"
      >{{ t("common.generate") }}</ZABtn
    >
    <ZABtn variant="text" size="small" :loading="loading" @click="load">{{
      t("common.refresh")
    }}</ZABtn>
  </div>
  <ZAAlert v-if="error" type="error">{{
    t("intelligence.load-error")
  }}</ZAAlert>
</template>
