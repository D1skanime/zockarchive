<script setup lang="ts">
import { ZAAlert, ZABtn, ZACheckbox, ZASelect, ZATextField } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  CatalogContributionDetail,
  CatalogIdentifierReviewInput,
  CatalogContributionHistory,
  CatalogContributionPage,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityContributionDetail from "@/v2/components/Community/CommunityContributionDetail.vue";
import CommunityProjection from "@/v2/components/Community/CommunityProjection.vue";
import CommunityResults from "@/v2/components/Community/CommunityResults.vue";
import CommunitySelection from "@/v2/components/Community/CommunitySelection.vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";
import { useConfirm } from "@/v2/composables/useConfirm";

const props = defineProps<{ namespace: string; split: boolean }>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const confirm = useConfirm();
const query = ref("");
const field = ref("");
const locale = ref("");
const platform = ref("");
const provider = ref("");
const status = ref("");
const sort = ref("id_asc");
const page = ref<CatalogContributionPage | null>(null);
const detail = ref<CatalogContributionDetail | null>(null);
const history = ref<CatalogContributionHistory | null>(null);
const cursor = ref<string | null>(null);
const loading = ref(false);
const error = ref("");
const reason = ref("");
const selectionRef = ref<InstanceType<typeof CommunitySelection> | null>(null);
const selected = ref<Record<string, boolean>>({});
const canToggle = ref(false);
let sequence = 0;
const param = (name: string) =>
  typeof route.query[name] === "string" ? (route.query[name] as string) : "";
const selectionFilters = computed(() => ({
  query: param("cq") || null,
  field: param("cfield") || null,
  locale: param("clocale") || null,
  platform: param("cplatform") || null,
  provider: param("cprovider") || null,
  status: param("cstatus") || null,
  platform_missing: false,
  missing: null,
}));
const pageIds = computed(() => page.value?.items.map((item) => item.id) ?? []);
async function load(next: string | null = null) {
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  page.value = null;
  detail.value = null;
  history.value = null;
  try {
    const result = (
      await configApi.get<CatalogContributionPage>(
        "/metadata-catalog/curation/contributions",
        {
          params: {
            namespace: props.namespace,
            query: param("cq") || undefined,
            field: param("cfield") || undefined,
            locale: param("clocale") || undefined,
            platform: param("cplatform") || undefined,
            provider: param("cprovider") || undefined,
            status: param("cstatus") || undefined,
            sort: param("csort") || "id_asc",
            cursor: next || undefined,
            limit: 50,
          },
        },
      )
    ).data;
    if (request === sequence) {
      page.value = result;
      cursor.value = next;
      const direct = param("contribution_id");
      if (/^[1-9][0-9]{0,8}$/.test(direct)) {
        void router.replace({
          query: { ...route.query, contribution_id: undefined },
        });
        void open(Number(direct));
      }
    }
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
function applyFilters() {
  const params = {
    cq: query.value,
    cfield: field.value,
    clocale: locale.value,
    cplatform: platform.value,
    cprovider: provider.value,
    cstatus: status.value,
    csort: sort.value,
  };
  if (
    Object.entries(params).every(
      ([key, value]) =>
        param(key) === value ||
        (key === "csort" && !param(key) && value === "id_asc"),
    ) &&
    !param("contribution_cursor")
  )
    void load();
  else
    void router.replace({
      query: {
        ...route.query,
        contribution_cursor: undefined,
        ...Object.fromEntries(
          Object.entries(params).map(([key, value]) => [
            key,
            value || undefined,
          ]),
        ),
      },
    });
}
async function open(id: number) {
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  reason.value = "";
  const namespace = props.namespace;
  try {
    const [resultResponse, historyResponse] = await Promise.all([
      configApi.get<CatalogContributionDetail>(
        `/metadata-catalog/curation/contributions/${id}`,
      ),
      configApi.get<CatalogContributionHistory>(
        `/metadata-catalog/curation/contributions/${id}/history`,
        { params: { limit: 50 } },
      ),
    ]);
    const result = resultResponse.data;
    if (
      request === sequence &&
      props.namespace === namespace &&
      result.namespace === namespace
    ) {
      detail.value = result;
      history.value = historyResponse.data;
    }
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
async function nextHistory() {
  if (!detail.value || !history.value?.next_after_revision) return;
  const id = detail.value.id;
  const request = ++sequence;
  loading.value = true;
  try {
    const result = await configApi.get<CatalogContributionHistory>(
      `/metadata-catalog/curation/contributions/${id}/history`,
      {
        params: {
          after_revision: history.value.next_after_revision,
          limit: 50,
        },
      },
    );
    if (request === sequence && detail.value?.id === id)
      history.value = result.data;
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
async function review(
  action:
    | "start_review"
    | "approve"
    | "request_changes"
    | "reject"
    | "mark_conflict"
    | "resolve_conflict",
  label: string,
  identifierReview?: CatalogIdentifierReviewInput,
) {
  if (!detail.value) return;
  const id = detail.value.id;
  const revision = detail.value.revision;
  const namespace = props.namespace;
  if (
    (action === "mark_conflict" || action === "resolve_conflict") &&
    !reason.value.trim()
  )
    return;
  if (
    !(await confirm({
      title: label,
      body: t("community.review-confirm"),
      tone: "warning",
    }))
  )
    return;
  if (
    !detail.value ||
    props.namespace !== namespace ||
    detail.value.id !== id ||
    detail.value.revision !== revision
  )
    return;
  loading.value = true;
  error.value = "";
  try {
    const result = await configApi.post<{
      revision: number;
      review_status: string;
    }>(`/metadata-catalog/curation/contributions/${id}/review`, {
      expected_revision: revision,
      action,
      identifier_review: identifierReview,
      reason: reason.value.trim() || undefined,
    });
    if (page.value)
      page.value.items = page.value.items
        .map((item) =>
          item.id === id
            ? {
                ...item,
                revision: result.data.revision,
                review_status: result.data.review_status,
              }
            : item,
        )
        .filter(
          (item) =>
            !param("cstatus") || item.review_status === param("cstatus"),
        );
    await open(id);
  } catch (cause) {
    error.value = communityErrorKey(cause);
  } finally {
    loading.value = false;
  }
}
watch(
  () => [
    props.namespace,
    route.query.cq,
    route.query.cfield,
    route.query.clocale,
    route.query.cplatform,
    route.query.cprovider,
    route.query.cstatus,
    route.query.csort,
    route.query.contribution_cursor,
  ],
  () => {
    query.value = param("cq");
    field.value = param("cfield");
    locale.value = param("clocale");
    platform.value = param("cplatform");
    provider.value = param("cprovider");
    status.value = param("cstatus");
    sort.value = param("csort") || "id_asc";
    void load(param("contribution_cursor") || null);
  },
  { immediate: true },
);
</script>

<template>
  <section class="d-flex flex-column ga-3">
    <h2>{{ t("community.contributions") }}</h2>
    <CommunityProjection
      :namespace="namespace"
      path="/metadata-catalog/curation/contribution-provider-index"
      :label="t('scan.section-providers')"
      @ready="load(param('contribution_cursor') || null)"
    />
    <div class="d-flex flex-wrap ga-2 align-center">
      <ZATextField
        v-model="query"
        :label="t('common.search')"
        @keyup.enter="applyFilters"
      />
      <ZATextField
        v-model="field"
        :label="t('common.kind')"
        @keyup.enter="applyFilters"
      />
      <ZATextField
        v-model="locale"
        :label="t('settings.language')"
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
          { value: 'oldest', title: `${t('intelligence.date')} ↑` },
          { value: 'newest', title: `${t('intelligence.date')} ↓` },
        ]"
      />
      <ZABtn :loading="loading" @click="applyFilters">{{
        t("common.search")
      }}</ZABtn>
    </div>
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <p v-if="loading && !page">{{ t("common.loading-ellipsis") }}</p>
    <p v-if="page && !page.items.length">{{ t("common.no-results") }}</p>
    <CommunitySelection
      ref="selectionRef"
      target="contribution"
      :namespace="namespace"
      :filters="selectionFilters"
      :page-ids="pageIds"
      @membership="selected = $event"
      @availability="canToggle = $event"
    />
    <CommunityResults :split="split && !!detail">
      <div
        v-for="item in page?.items"
        :key="item.id"
        class="d-flex flex-wrap align-center ga-2"
      >
        <ZACheckbox
          v-if="canToggle"
          :model-value="selected[String(item.id)] ?? false"
          :aria-label="
            t('intelligence.choose', { name: item.title ?? item.catalog_id })
          "
          @update:model-value="selectionRef?.toggle(item.id)"
        />
        <strong>{{ item.title ?? item.catalog_id }}</strong
        ><span
          >{{ item.field }} · {{ item.locale }} ·
          {{ t(`community.status-${item.review_status}`) }} ·
          {{ item.revision }}</span
        >
        <ZABtn size="small" variant="text" @click="open(item.id)">{{
          t("common.details")
        }}</ZABtn>
      </div>
      <template #detail>
        <CommunityContributionDetail
          v-if="detail"
          v-model:reason="reason"
          :detail="detail"
          :history="history"
          :loading="loading"
          @close="detail = null"
          @next-history="nextHistory"
          @review="review"
          @review-identifier="
            review('approve', t('community.review-approve'), $event)
          "
        />
      </template>
    </CommunityResults>
    <div class="d-flex ga-2">
      <ZABtn
        v-if="cursor"
        variant="text"
        @click="
          router.replace({
            query: { ...route.query, contribution_cursor: undefined },
          })
        "
        >{{ t("common.first-page") }}</ZABtn
      >
      <ZABtn
        v-if="page?.next_cursor"
        variant="text"
        @click="
          router.replace({
            query: { ...route.query, contribution_cursor: page.next_cursor },
          })
        "
        >{{ t("common.next-page") }}</ZABtn
      >
    </div>
  </section>
</template>
