<script setup lang="ts">
import { ZAAlert, ZABtn, ZASelect, ZATextField } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  CatalogEvidenceItem,
  CatalogEvidencePage,
  CatalogEvidenceReviewHistory,
  CatalogEvidenceReviewResponse,
  CatalogEvidenceWithdrawalHistory,
  CatalogGenerationResponse,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityEvidenceDetail from "@/v2/components/Community/CommunityEvidenceDetail.vue";
import CommunityEvidencePager from "@/v2/components/Community/CommunityEvidencePager.vue";
import CommunityEvidenceRow from "@/v2/components/Community/CommunityEvidenceRow.vue";
import CommunityProjection from "@/v2/components/Community/CommunityProjection.vue";
import CommunityResults from "@/v2/components/Community/CommunityResults.vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";
import { useCommunityPagination } from "@/v2/components/Community/useCommunityPagination";
import { useConfirm } from "@/v2/composables/useConfirm";

type ReviewStatus =
  "in_review" | "approved" | "rejected" | "withdrawal_requested";
const props = defineProps<{
  namespace: string;
  split: boolean;
  generations: CatalogGenerationResponse[];
}>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const confirm = useConfirm();
const page = ref<CatalogEvidencePage | null>(null);
const detail = ref<CatalogEvidenceItem | null>(null);
const history = ref<CatalogEvidenceReviewHistory | null>(null);
const withdrawals = ref<CatalogEvidenceWithdrawalHistory | null>(null);
const reason = ref("");
const loading = ref(false);
const error = ref("");
const catalog = ref("");
const platform = ref("");
const provider = ref("");
const source = ref("");
const language = ref("");
const region = ref("");
const state = ref("");
const category = ref("");
const status = ref("");
const validity = ref("");
const sort = ref("id_asc");
let sequence = 0;
const param = (key: string) =>
  typeof route.query[key] === "string" ? (route.query[key] as string) : "";
const available = computed(() =>
  props.generations.filter(
    (g) =>
      g.namespace === props.namespace &&
      ["active", "retired"].includes(g.state),
  ),
);
const activeGeneration = computed(
  () => available.value.find((g) => g.state === "active")?.id,
);
const generationId = computed(() => {
  const requested = Number(param("evidence_generation"));
  return available.value.some((g) => g.id === requested)
    ? requested
    : activeGeneration.value;
});
const generationItems = computed(() =>
  available.value.map((g) => ({
    value: String(g.id),
    title: `${g.id} · ${g.state === "active" ? t("intelligence.active") : t("intelligence.history")} · ${g.trust_level === "official" ? t("settings.metadata-catalog-official-package") : t("common.local")}`,
  })),
);
const generationValue = computed({
  get: () => (generationId.value ? String(generationId.value) : ""),
  set: (value) =>
    void router.replace({
      query: {
        ...route.query,
        evidence_generation: value || undefined,
        evidence_cursor: undefined,
      },
    }),
});
function filters() {
  return {
    evidence_id: /^[1-9][0-9]{0,8}$/.test(param("eid"))
      ? Number(param("eid"))
      : undefined,
    catalog_id: param("ecatalog") || undefined,
    platform: param("eplatform") || undefined,
    provider: param("eprovider") || undefined,
    source_namespace: param("esource") || undefined,
    language: param("elanguage") || undefined,
    region: param("eregion") || undefined,
    evidence_state: param("estate") || undefined,
    category: param("ecategory") || undefined,
    review_status: param("ereview") || undefined,
    validity: param("evalidity") || undefined,
    sort: param("esort") || "id_asc",
  };
}
const { previousCursors, nextPage, previousPage, firstPage } =
  useCommunityPagination(
    "evidence_cursor",
    () => JSON.stringify([props.namespace, generationId.value, filters()]),
    () => page.value?.next_cursor,
  );

async function load(cursor: string | null = null) {
  if (!generationId.value) return;
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  page.value = null;
  detail.value = null;
  history.value = null;
  withdrawals.value = null;
  try {
    const response = await configApi.get<CatalogEvidencePage>(
      "/metadata-catalog/curation/evidence",
      {
        params: {
          namespace: props.namespace,
          generation_id: generationId.value,
          ...filters(),
          cursor: cursor || undefined,
          limit: 50,
        },
      },
    );
    if (request === sequence) {
      page.value = response.data;
      const direct = filters().evidence_id;
      const match =
        direct && response.data.items.find((item) => item.id === direct);
      if (match) open(match);
    }
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
function applyFilters() {
  void router.replace({
    query: {
      ...route.query,
      ecatalog: catalog.value || undefined,
      eplatform: platform.value || undefined,
      eprovider: provider.value || undefined,
      esource: source.value || undefined,
      elanguage: language.value || undefined,
      eregion: region.value || undefined,
      estate: state.value || undefined,
      ecategory: category.value || undefined,
      ereview: status.value || undefined,
      evalidity: validity.value || undefined,
      esort: sort.value === "id_asc" ? undefined : sort.value,
      evidence_cursor: undefined,
      eid: undefined,
    },
  });
}
async function loadHistory(item: CatalogEvidenceItem, after?: number) {
  if (!page.value) return;
  const request = sequence;
  try {
    const response = await configApi.get<CatalogEvidenceReviewHistory>(
      `/metadata-catalog/curation/evidence/${item.id}/history`,
      {
        params: {
          namespace: props.namespace,
          generation_id: page.value.generation_id,
          after,
          limit: 50,
        },
      },
    );
    if (request === sequence && detail.value?.id === item.id)
      history.value = response.data;
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  }
}
async function loadWithdrawals(item: CatalogEvidenceItem, after?: number) {
  if (!page.value) return;
  const request = sequence;
  try {
    const response = await configApi.get<CatalogEvidenceWithdrawalHistory>(
      `/metadata-catalog/curation/evidence/${item.id}/withdrawals`,
      {
        params: {
          namespace: props.namespace,
          generation_id: page.value.generation_id,
          after,
          limit: 50,
        },
      },
    );
    if (request === sequence && detail.value?.id === item.id)
      withdrawals.value = response.data;
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  }
}
function open(item: CatalogEvidenceItem) {
  detail.value = item;
  reason.value = "";
  history.value = null;
  withdrawals.value = null;
  void loadHistory(item);
  void loadWithdrawals(item);
}
async function decide(statusValue: ReviewStatus, label: string) {
  const item = detail.value;
  const currentPage = page.value;
  if (!item || !currentPage || !reason.value.trim()) return;
  const checkedReason = reason.value.trim();
  if (
    !(await confirm({
      title: label,
      body: t("community.editorial-only"),
      tone: "warning",
    }))
  )
    return;
  if (
    detail.value?.id !== item.id ||
    page.value !== currentPage ||
    reason.value.trim() !== checkedReason
  )
    return;
  const request = sequence;
  loading.value = true;
  error.value = "";
  try {
    const response = await configApi.post<CatalogEvidenceReviewResponse>(
      `/metadata-catalog/curation/evidence/${item.id}/review`,
      {
        expected_generation: currentPage.generation_id,
        expected_projection: currentPage.projection_version,
        expected_evidence_revision: item.evidence_revision,
        expected_review_revision: item.review_revision,
        status: statusValue,
        reason: checkedReason,
      },
      { params: { namespace: props.namespace } },
    );
    if (request !== sequence || detail.value?.id !== item.id) return;
    const updated = {
      ...item,
      review_revision: response.data.review_revision,
      review_status: response.data.status,
    };
    detail.value = updated;
    currentPage.items = currentPage.items
      .map((row) => (row.id === item.id ? updated : row))
      .filter(
        (row) => !param("ereview") || row.review_status === param("ereview"),
      );
    reason.value = "";
    await loadHistory(updated);
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
watch(
  () => [
    props.namespace,
    generationId.value,
    route.query.ecatalog,
    route.query.eid,
    route.query.eplatform,
    route.query.eprovider,
    route.query.esource,
    route.query.elanguage,
    route.query.eregion,
    route.query.estate,
    route.query.ecategory,
    route.query.ereview,
    route.query.evalidity,
    route.query.esort,
    route.query.evidence_cursor,
  ],
  () => {
    catalog.value = param("ecatalog");
    platform.value = param("eplatform");
    provider.value = param("eprovider");
    source.value = param("esource");
    language.value = param("elanguage");
    region.value = param("eregion");
    state.value = param("estate");
    category.value = param("ecategory");
    status.value = param("ereview");
    validity.value = param("evalidity");
    sort.value = param("esort") || "id_asc";
    void load(param("evidence_cursor") || null);
  },
  { immediate: true },
);
</script>

<template>
  <section class="d-flex flex-column ga-3">
    <h2>{{ t("community.evidence") }}</h2>
    <ZASelect
      v-model="generationValue"
      :label="t('platform.generation')"
      :items="generationItems"
    />
    <CommunityProjection
      v-if="generationId"
      :namespace="namespace"
      :generation-id="generationId"
      path="/metadata-catalog/curation/evidence/index"
      :label="t('community.evidence')"
      @ready="load(param('evidence_cursor') || null)"
    />
    <div class="d-flex flex-wrap ga-2 align-center">
      <ZATextField
        v-model="catalog"
        :label="t('community.catalog')"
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
      <ZATextField
        v-model="source"
        :label="t('intelligence.origin')"
        @keyup.enter="applyFilters"
      />
      <ZATextField
        v-model="language"
        :label="t('settings.language')"
        @keyup.enter="applyFilters"
      />
      <ZATextField
        v-model="region"
        :label="t('platform.region')"
        @keyup.enter="applyFilters"
      />
      <ZASelect
        v-model="category"
        :label="t('common.kind')"
        :items="[
          { value: '', title: t('common.all') },
          ...[
            'provider_reference',
            'alternative_title',
            'region_context',
            'edition_context',
            'unknown',
          ].map((value) => ({
            value,
            title: t(`community.category-${value}`),
          })),
        ]"
      />
      <ZASelect
        v-model="state"
        :label="t('community.evidence-state')"
        :items="[
          { value: '', title: t('common.all') },
          { value: 'active', title: t('intelligence.active') },
          { value: 'conflicted', title: t('community.status-conflicted') },
          { value: 'tombstoned', title: t('intelligence.revoked') },
        ]"
      />
      <ZASelect
        v-model="status"
        :label="t('intelligence.status')"
        :items="[
          { value: '', title: t('common.all') },
          ...[
            'unreviewed',
            'in_review',
            'approved',
            'rejected',
            'withdrawal_requested',
          ].map((value) => ({ value, title: t(`community.status-${value}`) })),
        ]"
      />
      <ZASelect
        v-model="validity"
        :label="t('community.validity')"
        :items="[
          { value: '', title: t('common.all') },
          ...['valid', 'invalid', 'unknown'].map((value) => ({
            value,
            title: t(`community.validity-${value}`),
          })),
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
        t("common.apply")
      }}</ZABtn>
    </div>
    <p>{{ t("community.editorial-only") }}</p>
    <ZAAlert v-if="page && !page.withdrawal_index_complete" type="warning">
      {{ t("community.withdrawal-index-unavailable") }}
    </ZAAlert>
    <p v-if="page?.unsupported_categories.length">
      {{ t("community.categories-unsupported") }}
    </p>
    <p v-if="page?.as_of">{{ t("intelligence.date") }}: {{ page.as_of }}</p>
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <p v-if="page?.state === 'ready' && !page.items.length && !loading">
      {{ t("common.no-results") }}
    </p>
    <CommunityResults :split="split && !!detail">
      <CommunityEvidenceRow
        v-for="item in page?.items"
        :key="item.id"
        :item="item"
        @open="open(item)"
      />
      <template #detail>
        <CommunityEvidenceDetail
          v-if="detail && page"
          v-model:reason="reason"
          :namespace="namespace"
          :generation-id="page.generation_id"
          :active="page.generation_id === activeGeneration"
          :item="detail"
          :history="history"
          :withdrawals="withdrawals"
          :loading="loading"
          @close="detail = null"
          @next-history="
            detail &&
            history?.next_after &&
            loadHistory(detail, history.next_after)
          "
          @first-history="detail && loadHistory(detail)"
          @review="decide"
          @next-withdrawals="
            detail &&
            withdrawals?.next_after &&
            loadWithdrawals(detail, withdrawals.next_after)
          "
          @first-withdrawals="detail && loadWithdrawals(detail)"
        />
      </template>
    </CommunityResults>
    <CommunityEvidencePager
      :has-cursor="!!param('evidence_cursor')"
      :has-previous="previousCursors.length > 0"
      :has-next="!!page?.next_cursor"
      @first="firstPage"
      @previous="previousPage"
      @next="nextPage"
    />
  </section>
</template>
