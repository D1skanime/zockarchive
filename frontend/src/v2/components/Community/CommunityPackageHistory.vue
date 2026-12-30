<script setup lang="ts">
import { ZAAlert, ZABtn, ZASelect, ZATextField } from "@v2/lib";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type {
  CatalogCurationStatusResponse,
  CatalogPackageHistoryItem,
  CatalogPackageHistoryPage,
  CatalogGenerationEventPage,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityPublisherHistory from "@/v2/components/Community/CommunityPublisherHistory.vue";

const props = defineProps<{ namespace: string }>();
const { t } = useI18n();
const page = ref<CatalogPackageHistoryPage | null>(null);
const events = ref<CatalogGenerationEventPage | null>(null);
const detail = ref<CatalogPackageHistoryItem | null>(null);
const prefix = ref("");
const kind = ref("");
const busy = ref(false);
const canPublish = ref(false);
const error = ref(false);
const before = ref<number | null>(null);
const previous = ref<(number | null)[]>([]);
async function load(cursor: number | null = null) {
  busy.value = true;
  error.value = false;
  try {
    page.value = (
      await configApi.get<CatalogPackageHistoryPage>(
        "/metadata-catalog/package-history",
        {
          params: {
            namespace: props.namespace,
            release_prefix: prefix.value || undefined,
            package_type: kind.value || undefined,
            before_id: cursor || undefined,
            limit: 50,
          },
        },
      )
    ).data;
    before.value = cursor;
    detail.value = null;
    events.value = null;
  } catch {
    error.value = true;
  } finally {
    busy.value = false;
  }
}
function search() {
  previous.value = [];
  void load();
}
function next() {
  if (!page.value?.next_before_id) return;
  previous.value.push(before.value);
  void load(page.value.next_before_id);
}
function back() {
  if (!previous.value.length) return;
  const cursor = previous.value.pop() ?? null;
  void load(cursor);
}
async function show(
  item: CatalogPackageHistoryItem,
  cursor: number | null = null,
) {
  busy.value = true;
  error.value = false;
  try {
    detail.value = item;
    events.value = (
      await configApi.get<CatalogGenerationEventPage>(
        `/metadata-catalog/package-history/${item.generation_id}/events`,
        { params: { before_id: cursor || undefined, limit: 50 } },
      )
    ).data;
  } catch {
    error.value = true;
  } finally {
    busy.value = false;
  }
}
watch(() => props.namespace, search, { immediate: true });
void configApi
  .get<CatalogCurationStatusResponse>("/metadata-catalog/curation/status")
  .then(({ data }) => {
    canPublish.value = data.can_publish;
  })
  .catch(() => {
    canPublish.value = false;
  });
</script>

<template>
  <section class="d-flex flex-column ga-3">
    <h2>{{ t("community.package-history") }}</h2>
    <CommunityPublisherHistory v-if="canPublish" :namespace="namespace" />
    <p>{{ t("community.package-history-limits") }}</p>
    <div class="d-flex flex-wrap ga-2 align-center">
      <ZATextField
        v-model="prefix"
        :label="t('community.package-release-prefix')"
      />
      <ZASelect
        v-model="kind"
        :label="t('community.package-type')"
        :items="[
          { title: t('community.package-all'), value: '' },
          { title: 'Snapshot', value: 'snapshot' },
          { title: 'Delta', value: 'delta' },
        ]"
      />
      <ZABtn :loading="busy" @click="search">{{ t("common.search") }}</ZABtn>
    </div>
    <ZAAlert v-if="error" type="error">{{
      t("intelligence.load-error")
    }}</ZAAlert>
    <p v-if="page && !page.items.length">{{ t("common.no-results") }}</p>
    <div
      v-for="item in page?.items"
      :key="item.generation_id"
      class="d-flex flex-wrap ga-2 align-center"
    >
      <span
        >{{ item.release_id }} · #{{ item.release_sequence }} ·
        {{ item.package_type }} · {{ item.state }} · {{ item.created_at }}</span
      >
      <ZABtn variant="text" size="small" @click="show(item)">{{
        t("common.details")
      }}</ZABtn>
    </div>
    <div class="d-flex ga-2">
      <ZABtn v-if="previous.length" variant="text" @click="back">{{
        t("common.previous-page")
      }}</ZABtn>
      <ZABtn v-if="page?.next_before_id" variant="text" @click="next">{{
        t("common.next-page")
      }}</ZABtn>
    </div>
    <div v-if="detail" class="d-flex flex-column ga-2">
      <h3>
        {{ detail.release_id }} · {{ t("community.package-generation") }}
        {{ detail.generation_id }}
      </h3>
      <span
        >{{ t("community.package-base") }}:
        {{
          detail.base_manifest_digest || t("community.package-unknown")
        }}</span
      >
      <span
        >{{ t("community.package-target") }}: {{ detail.manifest_digest }}</span
      >
      <span
        >{{ t("community.package-publisher") }}:
        {{ detail.publisher || t("community.package-unknown") }}</span
      >
      <span
        >{{ t("community.package-signature") }}:
        {{ t(`community.package-signature-${detail.signature_status}`) }}</span
      >
      <h4>{{ t("community.package-events") }}</h4>
      <p v-if="events && !events.items.length">
        {{ t("community.package-events-unknown") }}
      </p>
      <div v-for="event in events?.items" :key="event.id">
        {{ event.created_at }} ·
        {{ t(`community.package-event-${event.action}`) }} ·
        {{ t("community.package-actor") }}
        {{ event.actor_id ?? t("community.package-unknown") }} ·
        {{ t("community.package-previous") }}
        {{ event.previous_generation_id ?? t("community.package-unknown") }}
      </div>
      <ZABtn
        v-if="events?.next_before_id"
        variant="text"
        @click="show(detail, events.next_before_id)"
        >{{ t("common.next-page") }}</ZABtn
      >
    </div>
  </section>
</template>
