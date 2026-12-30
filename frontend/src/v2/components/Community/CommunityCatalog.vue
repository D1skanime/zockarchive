<script setup lang="ts">
import { ZAAlert, ZABtn, ZACheckbox, ZASelect, ZATextField } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  CatalogEntryDetail,
  CatalogIdentifierPage,
  CatalogSearchResponse,
  CatalogTextPage,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityProjection from "@/v2/components/Community/CommunityProjection.vue";
import CommunityResults from "@/v2/components/Community/CommunityResults.vue";
import CommunitySelection from "@/v2/components/Community/CommunitySelection.vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";

const props = defineProps<{ namespace: string; split: boolean }>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const query = ref("");
const platform = ref("");
const provider = ref("");
const sort = ref("id_asc");
const status = ref("");
const page = ref<CatalogSearchResponse | null>(null);
const detail = ref<CatalogEntryDetail | null>(null);
const texts = ref<CatalogTextPage | null>(null);
const identifiers = ref<CatalogIdentifierPage | null>(null);
const cursor = ref<string | null>(null);
const loading = ref(false);
const error = ref("");
const selectionRef = ref<InstanceType<typeof CommunitySelection> | null>(null);
const selected = ref<Record<string, boolean>>({});
const canToggle = ref(false);
let sequence = 0;
const param = (name: string) =>
  typeof route.query[name] === "string" ? (route.query[name] as string) : "";
const selectionFilters = computed(() => ({
  query: param("q") || null,
  platform: param("platform") || null,
  platform_missing: param("platform_missing") === "1",
  provider: param("provider") || null,
  status: param("catalog_status") || null,
  locale: param("locale") || null,
  missing: param("missing") === "1" ? true : null,
  field: null,
}));
const pageIds = computed(
  () => page.value?.items.map((item) => item.catalog_id) ?? [],
);
async function load(next: string | null = null) {
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  page.value = null;
  detail.value = null;
  texts.value = null;
  identifiers.value = null;
  try {
    const result = (
      await configApi.get<CatalogSearchResponse>(
        "/metadata-catalog/curation/catalog",
        {
          params: {
            namespace: props.namespace,
            query: param("q") || undefined,
            provider: param("provider") || undefined,
            contribution_status: param("catalog_status") || undefined,
            sort: param("catalog_sort") || "id_asc",
            platform: param("platform") || undefined,
            platform_missing: param("platform_missing") === "1" || undefined,
            locale: param("locale") || undefined,
            missing: param("missing") === "1" ? true : undefined,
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
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
function applyFilters() {
  const next = {
    ...route.query,
    q: query.value || undefined,
    provider: provider.value || undefined,
    catalog_status: status.value || undefined,
    catalog_sort: sort.value || undefined,
    platform: platform.value || undefined,
    platform_missing: undefined,
    catalog_cursor: undefined,
  };
  if (
    param("q") === query.value &&
    param("provider") === provider.value &&
    param("platform") === platform.value &&
    param("catalog_status") === status.value &&
    (param("catalog_sort") || "id_asc") === sort.value &&
    !param("platform_missing") &&
    !param("catalog_cursor")
  )
    void load();
  else void router.replace({ query: next });
}
function clearFilters() {
  void router.replace({
    query: {
      ...route.query,
      q: undefined,
      provider: undefined,
      catalog_status: undefined,
      catalog_sort: undefined,
      platform: undefined,
      platform_missing: undefined,
      locale: undefined,
      missing: undefined,
      catalog_cursor: undefined,
    },
  });
}
async function open(id: string) {
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  try {
    const entry = await configApi.get<CatalogEntryDetail>(
      `/metadata-catalog/curation/catalog/${encodeURIComponent(id)}`,
      { params: { namespace: props.namespace } },
    );
    const params = {
      namespace: props.namespace,
      generation_id: entry.data.generation_id,
    };
    const [descriptions, refs] = await Promise.all([
      configApi.get<CatalogTextPage>(
        `/metadata-catalog/curation/catalog/${encodeURIComponent(id)}/texts`,
        { params: { ...params, limit: 10 } },
      ),
      configApi.get<CatalogIdentifierPage>(
        `/metadata-catalog/curation/catalog/${encodeURIComponent(id)}/identifiers`,
        { params: { ...params, limit: 50 } },
      ),
    ]);
    if (request === sequence) {
      if (
        entry.data.generation_id !== descriptions.data.generation_id ||
        entry.data.generation_id !== refs.data.generation_id
      )
        throw new Error("stale catalog");
      detail.value = entry.data;
      texts.value = descriptions.data;
      identifiers.value = refs.data;
    }
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
async function nextDetailPage(kind: "texts" | "identifiers") {
  if (!detail.value) return;
  const id = detail.value.catalog_id;
  const after =
    kind === "texts"
      ? texts.value?.next_after_id
      : identifiers.value?.next_after_id;
  if (!after) return;
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  try {
    const response = await configApi.get<
      CatalogTextPage | CatalogIdentifierPage
    >(`/metadata-catalog/curation/catalog/${encodeURIComponent(id)}/${kind}`, {
      params: {
        namespace: props.namespace,
        generation_id: detail.value.generation_id,
        after_id: after,
        limit: kind === "texts" ? 10 : 50,
      },
    });
    if (request === sequence && detail.value?.catalog_id === id) {
      if (kind === "texts") texts.value = response.data as CatalogTextPage;
      else identifiers.value = response.data as CatalogIdentifierPage;
    }
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
watch(
  () => [
    props.namespace,
    route.query.q,
    route.query.provider,
    route.query.catalog_status,
    route.query.catalog_sort,
    route.query.platform,
    route.query.platform_missing,
    route.query.locale,
    route.query.missing,
    route.query.catalog_cursor,
  ],
  () => {
    query.value = param("q");
    platform.value = param("platform");
    provider.value = param("provider");
    status.value = param("catalog_status");
    sort.value = param("catalog_sort") || "id_asc";
    void load(param("catalog_cursor") || null);
  },
  { immediate: true },
);
</script>

<template>
  <section class="d-flex flex-column ga-3">
    <h2>{{ t("community.catalog") }}</h2>
    <CommunityProjection
      :namespace="namespace"
      path="/metadata-catalog/curation/title-index"
      :label="t('common.search')"
      @ready="load(param('catalog_cursor') || null)"
    />
    <div class="d-flex flex-wrap ga-2 align-center">
      <ZATextField
        v-model="query"
        :label="t('common.search')"
        @keyup.enter="applyFilters"
      />
      <ZATextField
        v-model="platform"
        :label="t('common.platform')"
        @keyup.enter="applyFilters"
      />
      <ZATextField
        v-model="provider"
        :label="t('scan.section-providers')"
        @keyup.enter="applyFilters"
      />
      <ZASelect
        v-model="status"
        :label="t('intelligence.status')"
        :items="[
          { value: '', title: t('common.all') },
          ...[
            'draft',
            'in_review',
            'approved',
            'revision_requested',
            'rejected',
            'withdrawn',
            'conflicted',
          ].map((value) => ({ value, title: t(`community.status-${value}`) })),
        ]"
      />
      <ZASelect
        v-model="sort"
        :label="t('intelligence.sort')"
        :items="[
          { value: 'id_asc', title: 'ID ↑' },
          { value: 'id_desc', title: 'ID ↓' },
        ]"
      />
      <ZABtn :loading="loading" @click="applyFilters">{{
        t("common.search")
      }}</ZABtn>
      <ZABtn variant="text" @click="clearFilters">{{
        t("common.clear")
      }}</ZABtn>
    </div>
    <p v-if="param('locale')">
      {{ t("settings.language") }}: {{ param("locale") }} ·
      {{ t("settings.description") }}: {{ t("intelligence.unavailable") }}
    </p>
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <p v-if="loading && !page">{{ t("common.loading-ellipsis") }}</p>
    <p v-if="page?.generation_id === null">
      {{ t("intelligence.unavailable") }}
    </p>
    <p v-else-if="page && !page.items.length">{{ t("common.no-results") }}</p>
    <CommunitySelection
      ref="selectionRef"
      target="catalog"
      :namespace="namespace"
      :filters="selectionFilters"
      :page-ids="pageIds"
      @membership="selected = $event"
      @availability="canToggle = $event"
    />
    <CommunityResults :split="split && !!detail">
      <div
        v-for="item in page?.items"
        :key="item.catalog_id"
        class="d-flex flex-wrap ga-2 align-center"
      >
        <ZACheckbox
          v-if="canToggle"
          :model-value="selected[item.catalog_id] ?? false"
          :aria-label="t('intelligence.choose', { name: item.title })"
          @update:model-value="selectionRef?.toggle(item.catalog_id)"
        />
        <strong>{{ item.title }}</strong
        ><span>{{ item.platform ?? t("intelligence.unavailable") }}</span>
        <ZABtn size="small" variant="text" @click="open(item.catalog_id)">{{
          t("common.details")
        }}</ZABtn>
      </div>
      <template #detail>
        <div v-if="detail" class="d-flex flex-column ga-2">
          <h3>{{ detail.title }}</h3>
          <p>
            {{ detail.platform }} · {{ detail.revision }} ·
            {{ detail.source_label }}
          </p>
          <p
            v-for="identifier in identifiers?.items"
            :key="identifier.namespace + identifier.value"
          >
            {{ identifier.namespace }} · {{ identifier.value }}
          </p>
          <ZABtn
            v-if="identifiers?.next_after_id"
            size="small"
            variant="text"
            @click="nextDetailPage('identifiers')"
            >{{ t("common.next-page") }}</ZABtn
          >
          <div v-for="item in texts?.items" :key="item.field + item.locale">
            <strong>{{ item.locale }}</strong>
            <p>{{ item.value }}</p>
          </div>
          <ZABtn
            v-if="texts?.next_after_id"
            size="small"
            variant="text"
            @click="nextDetailPage('texts')"
            >{{ t("common.next-page") }}</ZABtn
          >
          <ZABtn variant="text" @click="detail = null">{{
            t("common.close")
          }}</ZABtn>
        </div>
      </template>
    </CommunityResults>
    <div class="d-flex ga-2">
      <ZABtn
        v-if="cursor"
        variant="text"
        @click="
          router.replace({
            query: { ...route.query, catalog_cursor: undefined },
          })
        "
        >{{ t("common.first-page") }}</ZABtn
      >
      <ZABtn
        v-if="page?.next_cursor"
        variant="text"
        @click="
          router.replace({
            query: { ...route.query, catalog_cursor: page.next_cursor },
          })
        "
        >{{ t("common.next-page") }}</ZABtn
      >
    </div>
  </section>
</template>
