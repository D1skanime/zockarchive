<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { onBeforeUnmount, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type {
  EditorialJobEventPage,
  EditorialJobResponse,
  EditorialJobResultPage,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import { communityErrorKey } from "@/v2/components/Community/communityError";
import { useConfirm } from "@/v2/composables/useConfirm";

const props = defineProps<{ id: string }>();
const emit = defineEmits<{ close: [] }>();
const { t } = useI18n();
const confirm = useConfirm();
const root = "/metadata-catalog/curation/editorial-jobs";
const job = ref<EditorialJobResponse | null>(null);
const results = ref<EditorialJobResultPage | null>(null);
const events = ref<EditorialJobEventPage | null>(null);
const loading = ref(false);
const error = ref("");
let sequence = 0;
let timer: ReturnType<typeof setTimeout> | undefined;
function stop() {
  if (timer) clearTimeout(timer);
  timer = undefined;
}
const running = (state: string) =>
  ["queued", "validating", "running", "undo_queued", "undoing"].includes(state);
async function load(id = props.id) {
  const request = ++sequence;
  try {
    const result = (await configApi.get<EditorialJobResponse>(`${root}/${id}`))
      .data;
    if (request !== sequence || props.id !== id) return;
    job.value = result;
    if (running(result.state)) timer = setTimeout(() => void load(id), 1500);
    else await loadResults();
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  }
}
async function loadResults(after = "") {
  const id = props.id;
  try {
    const result = (
      await configApi.get<EditorialJobResultPage>(`${root}/${id}/results`, {
        params: { after: after || undefined, limit: 50 },
      })
    ).data;
    if (props.id === id) results.value = result;
  } catch (cause) {
    error.value = communityErrorKey(cause);
  }
}
async function loadEvents(after = 0) {
  const id = props.id;
  try {
    const result = (
      await configApi.get<EditorialJobEventPage>(`${root}/${id}/events`, {
        params: { after_id: after, limit: 50 },
      })
    ).data;
    if (props.id === id) events.value = result;
  } catch (cause) {
    error.value = communityErrorKey(cause);
  }
}
async function action(name: "retry" | "undo") {
  if (!job.value) return;
  const id = job.value.id;
  if (
    name === "undo" &&
    !(await confirm({
      title: t("community.job-undo"),
      body: t("community.job-undo-body"),
      tone: "warning",
    }))
  )
    return;
  if (props.id !== id) return;
  stop();
  sequence++;
  loading.value = true;
  error.value = "";
  try {
    job.value = (
      await configApi.post<EditorialJobResponse>(`${root}/${id}/${name}`)
    ).data;
    void load(id);
  } catch (cause) {
    error.value = communityErrorKey(cause);
  } finally {
    loading.value = false;
  }
}
function outcome(value: string | null) {
  if (value === "applied") return t("intelligence.confirmed");
  if (value === "excluded") return t("community.excluded");
  if (value === "conflict") return t("intelligence.conflict");
  if (value === "skipped_stale" || value === "generation_changed")
    return t("community.stale");
  if (value === "undone") return t("intelligence.revoked");
  return t("intelligence.unavailable");
}
function eventLabel(action: string) {
  const keys: Record<string, string> = {
    confirmed: "community.job-confirm",
    validated: "intelligence.confirmed",
    completed: "settings.completed",
    undo_requested: "community.job-undo",
    undo_completed: "intelligence.revoked",
    retry: "common.refresh",
    stale: "community.stale",
    failed: "settings.failed",
    queue_failed: "settings.failed",
  };
  return t(keys[action] ?? "intelligence.unavailable");
}
watch(
  () => props.id,
  (id) => {
    stop();
    sequence++;
    job.value = null;
    results.value = null;
    events.value = null;
    error.value = "";
    void load(id);
  },
  { immediate: true },
);
onBeforeUnmount(() => {
  stop();
  sequence++;
});
</script>

<template>
  <section class="d-flex flex-column ga-2">
    <h3>{{ t("settings.tasks") }}</h3>
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <template v-if="job">
      <p>
        {{
          job.action === "translation_assignment"
            ? t("community.assign-translation")
            : t("community.review-start")
        }}
        · {{ job.created_at }}
      </p>
      <p v-if="['undo_queued', 'undoing', 'undone'].includes(job.state)">
        {{ t("settings.progress") }}: {{ job.undo_processed }} /
        {{ job.applied_count }}
      </p>
      <p v-else-if="job.state === 'validating'">
        {{ t("settings.progress") }}: {{ job.validation_processed }} /
        {{ job.total_count }}
      </p>
      <p v-else>
        {{ t("settings.progress") }}: {{ job.processed_count }} /
        {{ job.total_count }}
      </p>
      <p>
        {{ t("settings.completed") }}: {{ job.applied_count }} ·
        {{ t("community.excluded") }}: {{ job.excluded_count }} ·
        {{ t("community.conflicts") }}: {{ job.conflict_count }}
      </p>
      <p v-if="job.state === 'complete'">{{ t("settings.completed") }}</p>
      <p v-else-if="job.state === 'undone'">
        {{ t("intelligence.revoked") }} · {{ job.undo_processed }} ·
        {{ t("community.conflicts") }}: {{ job.undo_conflicts }}
      </p>
      <ZAAlert v-else-if="job.state === 'stale'" type="warning">{{
        t("community.stale")
      }}</ZAAlert>
      <ZAAlert v-else-if="job.state === 'failed'" type="error">{{
        t("settings.failed")
      }}</ZAAlert>
      <p v-else>{{ t("common.loading-ellipsis") }}</p>
      <div class="d-flex flex-wrap ga-2">
        <ZABtn
          v-if="
            job.state === 'failed' ||
            running(job.state) ||
            (job.state === 'stale' && job.processed_count < job.total_count)
          "
          variant="text"
          :loading="loading"
          @click="action('retry')"
          >{{ t("common.refresh") }}</ZABtn
        >
        <ZABtn
          v-if="
            ['complete', 'failed', 'stale'].includes(job.state) &&
            job.applied_count
          "
          :loading="loading"
          @click="action('undo')"
          >{{ t("community.job-undo") }}</ZABtn
        >
        <ZABtn variant="text" @click="loadEvents()">{{
          t("intelligence.history")
        }}</ZABtn>
        <ZABtn variant="text" @click="emit('close')">{{
          t("common.close")
        }}</ZABtn>
      </div>
      <div v-if="events" class="d-flex flex-column ga-1">
        <p v-for="event in events.items" :key="event.id">
          {{ event.created_at }} ·
          {{ event.actor_id ?? t("intelligence.unavailable") }} ·
          {{ eventLabel(event.action) }}
        </p>
        <ZABtn
          v-if="events.next_after_id"
          size="small"
          variant="text"
          @click="loadEvents(events.next_after_id)"
          >{{ t("common.next-page") }}</ZABtn
        >
      </div>
      <div v-if="results" class="d-flex flex-column ga-1">
        <p v-for="item in results.items" :key="item.source_key">
          {{ item.source_label }} · {{ item.expected_revision }} ·
          {{ outcome(item.outcome)
          }}<span v-if="item.undo_outcome">
            · {{ outcome(item.undo_outcome) }}</span
          >
        </p>
        <ZABtn
          v-if="results.next_after"
          size="small"
          variant="text"
          @click="loadResults(results.next_after)"
          >{{ t("common.next-page") }}</ZABtn
        >
      </div>
    </template>
  </section>
</template>
