<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type { PublicationHistoryPage } from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityPublicationJob from "@/v2/components/Community/CommunityPublicationJob.vue";

const props = defineProps<{ namespace: string }>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const page = ref<PublicationHistoryPage | null>(null);
const loading = ref(false);
const error = ref(false);
const cursor = ref<string | null>(null);
const previous = ref<(string | null)[]>([]);
let sequence = 0;
async function load(next: string | null = null) {
  const request = ++sequence;
  loading.value = true;
  error.value = false;
  try {
    const result = (
      await configApi.get<PublicationHistoryPage>(
        "/metadata-catalog/curation/publications",
        {
          params: {
            namespace: props.namespace,
            cursor: next || undefined,
            limit: 50,
          },
        },
      )
    ).data;
    if (request === sequence) {
      page.value = result;
      cursor.value = next;
    }
  } catch {
    if (request === sequence) error.value = true;
  } finally {
    if (request === sequence) loading.value = false;
  }
}
function next() {
  if (!page.value?.next_cursor) return;
  previous.value.push(cursor.value);
  void load(page.value.next_cursor);
}
function back() {
  if (!previous.value.length) return;
  void load(previous.value.pop() ?? null);
}
function open(id: string) {
  void router.replace({ query: { ...route.query, publication: id } });
}
watch(
  () => props.namespace,
  () => {
    previous.value = [];
    void load();
  },
  { immediate: true },
);
</script>

<template>
  <section class="d-flex flex-column ga-2">
    <h3>{{ t("community.publication-history") }}</h3>
    <p>{{ t("community.publication-history-note") }}</p>
    <ZAAlert v-if="error" type="error">{{
      t("intelligence.load-error")
    }}</ZAAlert>
    <p v-if="page && !page.items.length">{{ t("common.no-results") }}</p>
    <div
      v-for="item in page?.items"
      :key="item.id"
      class="d-flex flex-wrap ga-2 align-center"
    >
      <span
        >{{ item.release_id }} · #{{ item.release_sequence }} ·
        {{ item.state }} · {{ item.created_at }}</span
      >
      <ZABtn variant="text" size="small" @click="open(item.id)">{{
        t("common.details")
      }}</ZABtn>
    </div>
    <div class="d-flex ga-2">
      <ZABtn variant="text" :loading="loading" @click="load()">{{
        t("common.refresh")
      }}</ZABtn>
      <ZABtn v-if="previous.length" variant="text" @click="back">{{
        t("common.previous-page")
      }}</ZABtn>
      <ZABtn v-if="page?.next_cursor" variant="text" @click="next">{{
        t("common.next-page")
      }}</ZABtn>
    </div>
    <CommunityPublicationJob
      v-if="typeof route.query.publication === 'string'"
      :id="route.query.publication"
    />
  </section>
</template>
