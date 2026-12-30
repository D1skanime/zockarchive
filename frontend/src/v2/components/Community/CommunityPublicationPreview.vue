<script setup lang="ts">
import { ZAAlert, ZABtn, ZACheckbox, ZASelect, ZATextField } from "@v2/lib";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  CatalogCurationStatusResponse,
  EditorialSelectionResponse,
  PublicationPreviewPage,
  PublicationResponse,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import { useConfirm } from "@/v2/composables/useConfirm";

const props = defineProps<{ selection: EditorialSelectionResponse }>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const confirm = useConfirm();
const page = ref<PublicationPreviewPage | null>(null);
const canPublish = ref(false);
const releaseId = ref("");
const packageMode = ref("delta");
const baseConfirmed = ref(false);
const busy = ref(false);
const error = ref(false);
const previous = ref<number[]>([]);
const after = ref(0);
let sequence = 0;
async function load(cursor = 0) {
  const request = ++sequence;
  busy.value = true;
  error.value = false;
  try {
    const [detail, status] = await Promise.all([
      configApi.get<PublicationPreviewPage>(
        `/metadata-catalog/curation/selections/${props.selection.id}/package-preview`,
        {
          params: {
            revision: props.selection.revision,
            attempt: props.selection.preview_attempt,
            after: cursor,
            limit: 50,
          },
        },
      ),
      configApi.get<CatalogCurationStatusResponse>(
        "/metadata-catalog/curation/status",
      ),
    ]);
    if (request === sequence) {
      page.value = detail.data;
      canPublish.value = status.data.can_publish;
      after.value = cursor;
    }
  } catch {
    if (request === sequence) error.value = true;
  } finally {
    if (request === sequence) busy.value = false;
  }
}
function next() {
  if (!page.value?.next_after) return;
  previous.value.push(after.value);
  void load(page.value.next_after);
}
function back() {
  if (!previous.value.length) return;
  void load(previous.value.pop() ?? 0);
}
async function prepare() {
  const current = page.value;
  const selected = {
    id: props.selection.id,
    revision: props.selection.revision,
    preview_attempt: props.selection.preview_attempt,
  };
  const release = releaseId.value.trim();
  const mode = packageMode.value;
  if (
    !current ||
    !canPublish.value ||
    !baseConfirmed.value ||
    !releaseId.value.trim()
  )
    return;
  if (
    !(await confirm({
      title: t("community.publication-confirm-title"),
      body: t("community.publication-confirm-body"),
      tone: "warning",
    }))
  )
    return;
  if (
    selected.id !== props.selection.id ||
    selected.revision !== props.selection.revision ||
    selected.preview_attempt !== props.selection.preview_attempt ||
    release !== releaseId.value.trim() ||
    mode !== packageMode.value ||
    !baseConfirmed.value ||
    page.value !== current
  )
    return;
  busy.value = true;
  error.value = false;
  try {
    const result = (
      await configApi.post<PublicationResponse>(
        `/metadata-catalog/curation/selections/${selected.id}/publications`,
        {
          expected_revision: selected.revision,
          preview_attempt: selected.preview_attempt,
          release_id: release,
          base_public_confirmed: true,
          package_mode: mode,
        },
      )
    ).data;
    await router.replace({
      query: { ...route.query, tab: "packages", publication: result.id },
    });
  } catch {
    error.value = true;
  } finally {
    busy.value = false;
  }
}
watch(
  () => [
    props.selection.id,
    props.selection.revision,
    props.selection.preview_attempt,
  ],
  () => {
    previous.value = [];
    baseConfirmed.value = false;
    releaseId.value = "";
    void load();
  },
  { immediate: true },
);
</script>

<template>
  <section class="d-flex flex-column ga-2">
    <h4>{{ t("community.publication-reviewed-fields") }}</h4>
    <ZAAlert v-if="error" type="error">{{
      t("community.publication-preview-stale")
    }}</ZAAlert>
    <template v-if="page">
      <span
        >{{ t("community.package-base") }}: {{ page.base_manifest_digest }} ·
        {{ page.base_trust }}</span
      >
      <span
        >{{ t("community.publication-target-sequence") }}:
        {{ page.target_sequence }}</span
      >
      <article
        v-for="item in page.items"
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
          >{{ t("community.proposed-value") }}: {{ item.proposed_value }}</span
        >
      </article>
      <div class="d-flex ga-2">
        <ZABtn
          v-if="previous.length"
          variant="text"
          :loading="busy"
          @click="back"
          >{{ t("common.previous-page") }}</ZABtn
        >
        <ZABtn
          v-if="page.next_after"
          variant="text"
          :loading="busy"
          @click="next"
          >{{ t("common.next-page") }}</ZABtn
        >
      </div>
      <template v-if="canPublish">
        <p>{{ t("community.publication-unsigned-note") }}</p>
        <ZASelect
          v-model="packageMode"
          :label="t('community.package-type')"
          :items="[
            { title: 'Delta', value: 'delta' },
            { title: 'Snapshot', value: 'snapshot' },
          ]"
        />
        <p v-if="packageMode === 'snapshot'">
          {{ t("community.publication-snapshot-note") }}
        </p>
        <ZAAlert
          v-if="packageMode === 'delta' && page.base_trust !== 'official'"
          type="warning"
          >{{ t("community.publication-official-base-required") }}</ZAAlert
        >
        <ZATextField
          v-model="releaseId"
          :label="t('community.publication-release-id')"
        />
        <ZACheckbox
          v-model="baseConfirmed"
          :label="t('community.publication-base-confirmation')"
        />
        <ZABtn
          :disabled="
            !baseConfirmed ||
            !releaseId.trim() ||
            (packageMode === 'delta' && page.base_trust !== 'official') ||
            (selection.preview_counts?.package_facts?.unknown ?? 1) > 0 ||
            !selection.preview_counts?.eligible
          "
          :loading="busy"
          @click="prepare"
          >{{ t("community.publication-prepare") }}</ZABtn
        >
      </template>
      <p v-else>{{ t("community.publication-publisher-required") }}</p>
    </template>
  </section>
</template>
