<script setup lang="ts">
import { ZAAlert, ZABtn, ZATextField } from "@v2/lib";
import { onBeforeUnmount, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type {
  PublicationChangePage,
  PublicationResponse,
  PublicationShardPage,
} from "@/__generated__";
import { configApi } from "@/services/api/config";

const props = defineProps<{ id: string }>();
const { t } = useI18n();
const job = ref<PublicationResponse | null>(null);
const changes = ref<PublicationChangePage | null>(null);
const shards = ref<PublicationShardPage | null>(null);
const outcome = ref("");
const field = ref("");
const locale = ref("");
const platform = ref("");
const busy = ref(false);
const error = ref(false);
const after = ref(0);
const previous = ref<number[]>([]);
let timer: ReturnType<typeof setTimeout> | undefined;
let sequence = 0;
let changeSequence = 0;
let shardSequence = 0;
function stop() {
  if (timer) clearTimeout(timer);
  timer = undefined;
}
async function loadChanges(cursor = 0) {
  const request = ++changeSequence;
  const id = props.id;
  try {
    const result = (
      await configApi.get<PublicationChangePage>(
        `/metadata-catalog/curation/publications/${props.id}/changes`,
        {
          params: {
            after: cursor,
            limit: 50,
            outcome: outcome.value || undefined,
            field_name: field.value || undefined,
            locale: locale.value || undefined,
            platform: platform.value || undefined,
          },
        },
      )
    ).data;
    if (request === changeSequence && id === props.id) {
      changes.value = result;
      after.value = cursor;
    }
  } catch {
    if (request === changeSequence && id === props.id) error.value = true;
  }
}
async function loadShards(cursor = 0) {
  const request = ++shardSequence;
  const id = props.id;
  try {
    const result = (
      await configApi.get<PublicationShardPage>(
        `/metadata-catalog/curation/publications/${props.id}/shards`,
        { params: { after: cursor, limit: 50 } },
      )
    ).data;
    if (request === shardSequence && id === props.id) shards.value = result;
  } catch {
    if (request === shardSequence && id === props.id) error.value = true;
  }
}
async function poll() {
  const request = ++sequence;
  stop();
  try {
    const result = (
      await configApi.get<PublicationResponse>(
        `/metadata-catalog/curation/publications/${props.id}`,
      )
    ).data;
    if (request !== sequence) return;
    job.value = result;
    if (["queued", "validating", "running"].includes(result.state))
      timer = setTimeout(() => void poll(), 1000);
    else if (result.state === "ready_unsigned")
      await Promise.all([loadChanges(), loadShards()]);
  } catch {
    if (request === sequence) error.value = true;
  }
}
async function retry() {
  busy.value = true;
  error.value = false;
  try {
    job.value = (
      await configApi.post<PublicationResponse>(
        `/metadata-catalog/curation/publications/${props.id}/retry`,
      )
    ).data;
    await poll();
  } catch {
    error.value = true;
  } finally {
    busy.value = false;
  }
}
async function download(path: string, filename: string) {
  busy.value = true;
  error.value = false;
  try {
    const data = (await configApi.get<Blob>(path, { responseType: "blob" }))
      .data;
    const url = URL.createObjectURL(data);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch {
    error.value = true;
  } finally {
    busy.value = false;
  }
}
function search() {
  previous.value = [];
  void loadChanges();
}
function next() {
  if (!changes.value?.next_after) return;
  previous.value.push(after.value);
  void loadChanges(changes.value.next_after);
}
function back() {
  if (!previous.value.length) return;
  void loadChanges(previous.value.pop() ?? 0);
}
watch(
  () => props.id,
  () => {
    sequence++;
    changeSequence++;
    shardSequence++;
    stop();
    job.value = null;
    changes.value = null;
    shards.value = null;
    error.value = false;
    void poll();
  },
  { immediate: true },
);
onBeforeUnmount(() => {
  sequence++;
  changeSequence++;
  shardSequence++;
  stop();
});
</script>

<template>
  <section class="d-flex flex-column ga-2" aria-live="polite">
    <h3>{{ t("community.publication-job") }}</h3>
    <ZAAlert v-if="error" type="error">{{
      t("community.publication-action-error")
    }}</ZAAlert>
    <template v-if="job">
      <strong
        >{{ job.release_id }} · {{ job.state }} · {{ job.processed }} /
        {{ job.included }}</strong
      >
      <span
        >{{ t("community.package-base-generation") }} {{ job.generation_id }} ·
        {{ job.base_manifest_digest }} · #{{ job.release_sequence }}</span
      >
      <p v-if="job.error_code">
        {{ t("community.publication-error-code") }}: {{ job.error_code }}
      </p>
      <ZABtn
        v-if="['failed', 'queued', 'validating', 'running'].includes(job.state)"
        :loading="busy"
        @click="retry"
        >{{ t("community.publication-retry") }}</ZABtn
      >
      <template v-if="job.state === 'ready_unsigned'">
        <p>{{ t("community.publication-unsigned-note") }}</p>
        <ZABtn
          size="small"
          :loading="busy"
          @click="
            download(
              `/metadata-catalog/curation/publications/${id}/manifest`,
              'manifest.json',
            )
          "
          >{{ t("common.download") }}: manifest.json</ZABtn
        >
        <div
          v-for="shard in shards?.items"
          :key="shard.ordinal"
          class="d-flex flex-wrap ga-2 align-center"
        >
          <span
            >{{ shard.name }} · {{ shard.size_bytes }} ·
            {{ shard.digest }}</span
          >
          <ZABtn
            size="small"
            variant="text"
            :loading="busy"
            @click="
              download(
                `/metadata-catalog/curation/publications/${id}/shards/${shard.ordinal}`,
                shard.name,
              )
            "
            >{{ t("common.download") }}</ZABtn
          >
        </div>
        <ZABtn
          v-if="shards?.next_after"
          size="small"
          variant="text"
          @click="loadShards(shards.next_after)"
          >{{ t("common.next-page") }}</ZABtn
        >
        <h4>{{ t("community.publication-reviewed-fields") }}</h4>
        <div class="d-flex flex-wrap ga-2">
          <ZATextField v-model="outcome" :label="t('intelligence.status')" />
          <ZATextField v-model="field" :label="t('common.kind')" />
          <ZATextField v-model="locale" :label="t('settings.language')" />
          <ZATextField v-model="platform" :label="t('common.platform')" />
          <ZABtn @click="search">{{ t("common.search") }}</ZABtn>
        </div>
        <article
          v-for="item in changes?.items"
          :key="item.field_id"
          class="d-flex flex-column ga-1"
        >
          <strong
            >{{ item.catalog_id }} · {{ item.field_name }} · {{ item.locale }} ·
            {{ item.platform || t("community.package-unknown") }} ·
            {{ t(`community.publication-outcome-${item.outcome}`) }} · r{{
              item.field_revision
            }}</strong
          >
          <span v-if="item.valid_until"
            >{{ t("community.validity") }}: {{ item.valid_until }}</span
          >
          <span v-if="item.old_value !== null"
            >{{ t("community.current-value") }}: {{ item.old_value }}</span
          >
          <span v-if="item.proposed_value !== null"
            >{{ t("community.proposed-value") }}:
            {{ item.proposed_value }}</span
          >
        </article>
        <div class="d-flex ga-2">
          <ZABtn v-if="previous.length" variant="text" @click="back">{{
            t("common.previous-page")
          }}</ZABtn>
          <ZABtn v-if="changes?.next_after" variant="text" @click="next">{{
            t("common.next-page")
          }}</ZABtn>
        </div>
      </template>
    </template>
  </section>
</template>
