<script setup lang="ts">
import { ZAAlert, ZABtn, ZACheckbox, ZASelect, ZATextField } from "@v2/lib";
import { storeToRefs } from "pinia";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  CatalogConflictOverviewPage,
  CatalogIdentityConflictDetail,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityConflictFacts from "@/v2/components/Community/CommunityConflictFacts.vue";
import CommunityConflictNavigation from "@/v2/components/Community/CommunityConflictNavigation.vue";
import CommunityProjection from "@/v2/components/Community/CommunityProjection.vue";
import CommunityResults from "@/v2/components/Community/CommunityResults.vue";
import CommunitySelection from "@/v2/components/Community/CommunitySelection.vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";
import { useConfirm } from "@/v2/composables/useConfirm";
import storeAuth from "@/v2/data/adapters/legacy/stores/auth";

const props = defineProps<{ namespace: string; split: boolean }>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const { scopes } = storeToRefs(storeAuth());
const confirm = useConfirm();
const page = ref<CatalogConflictOverviewPage | null>(null);
const cursor = ref<string | null>(null);
const loading = ref(false);
const error = ref("");
const detail = ref<CatalogIdentityConflictDetail | null>(null);
const reason = ref("");
const provider = ref("");
const platform = ref("");
const kind = ref("");
const status = ref("");
const risk = ref("");
const sort = ref("newest");
const since = ref("");
const until = ref("");
const selectionRef = ref<InstanceType<typeof CommunitySelection> | null>(null);
const selected = ref<Record<string, boolean>>({});
const canToggle = ref(false);
let sequence = 0;
const param = (key: string) =>
  typeof route.query[key] === "string" ? (route.query[key] as string) : "";
const dateValue = (key: string) => {
  const value = param(key);
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toISOString();
};
const selectionFilters = computed(() => ({
  query: null,
  field: null,
  locale: null,
  platform: param("fplatform") || null,
  platform_missing: false,
  provider: param("fprovider") || null,
  status: param("fstatus") || null,
  risk:
    param("frisk") === "potential"
      ? ("potential" as const)
      : param("frisk") === "unknown"
        ? ("unknown" as const)
        : null,
  missing: null,
  kind: param("fkind") || null,
  since: dateValue("fsince"),
  until: dateValue("funtil"),
  sort: param("fsort") === "oldest" ? ("oldest" as const) : ("newest" as const),
}));
const pageIds = computed(
  () => page.value?.items.map((item) => `${item.source}:${item.id}`) ?? [],
);
async function load(next: string | null = null) {
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  page.value = null;
  try {
    const result = (
      await configApi.get<CatalogConflictOverviewPage>(
        "/metadata-catalog/curation/conflict-overview",
        {
          params: {
            namespace: props.namespace,
            provider: param("fprovider") || undefined,
            platform: param("fplatform") || undefined,
            kind: param("fkind") || undefined,
            status: param("fstatus") || undefined,
            risk: param("frisk") || undefined,
            sort: param("fsort") || "newest",
            since: param("fsince")
              ? new Date(param("fsince")).toISOString()
              : undefined,
            until: param("funtil")
              ? new Date(param("funtil")).toISOString()
              : undefined,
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
  const params = {
    fprovider: provider.value,
    fplatform: platform.value,
    fkind: kind.value,
    fstatus: status.value,
    frisk: risk.value,
    fsort: sort.value,
    fsince: since.value,
    funtil: until.value,
  };
  if (
    Object.entries(params).every(
      ([key, value]) =>
        param(key) === value ||
        (key === "fsort" && !param(key) && value === "newest"),
    ) &&
    !param("conflict_cursor")
  )
    void load();
  else
    void router.replace({
      query: {
        ...route.query,
        conflict_cursor: undefined,
        ...Object.fromEntries(
          Object.entries(params).map(([key, value]) => [
            key,
            value || undefined,
          ]),
        ),
      },
    });
}
async function open(id: string, after?: string | null) {
  const request = ++sequence;
  if (detail.value?.group.id !== id) reason.value = "";
  loading.value = true;
  error.value = "";
  const namespace = props.namespace;
  try {
    const result = (
      await configApi.get<CatalogIdentityConflictDetail>(
        `/metadata-catalog/curation/identity-conflicts/${id}`,
        { params: { namespace, after: after || undefined, limit: 50 } },
      )
    ).data;
    if (request === sequence && props.namespace === namespace)
      detail.value = result;
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
async function review(outcome: "confirmed" | "not_conflict", label: string) {
  if (!detail.value || !reason.value.trim()) return;
  const id = detail.value.group.id;
  const revision = detail.value.group.revision;
  const namespace = props.namespace;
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
    detail.value.group.id !== id ||
    detail.value.group.revision !== revision
  )
    return;
  loading.value = true;
  error.value = "";
  try {
    await configApi.post(
      `/metadata-catalog/curation/identity-conflicts/${id}/review`,
      { expected_revision: revision, outcome, rationale: reason.value.trim() },
      { params: { namespace } },
    );
    await load(param("conflict_cursor") || null);
    await open(id);
    reason.value = "";
  } catch (cause) {
    error.value = communityErrorKey(cause);
  } finally {
    loading.value = false;
  }
}
watch(
  () => [
    props.namespace,
    route.query.fprovider,
    route.query.fplatform,
    route.query.fkind,
    route.query.fstatus,
    route.query.frisk,
    route.query.fsort,
    route.query.fsince,
    route.query.funtil,
    route.query.conflict_cursor,
  ],
  () => {
    detail.value = null;
    reason.value = "";
    provider.value = param("fprovider");
    platform.value = param("fplatform");
    kind.value = param("fkind");
    status.value = param("fstatus");
    risk.value = param("frisk");
    sort.value = param("fsort") || "newest";
    since.value = param("fsince");
    until.value = param("funtil");
    void load(param("conflict_cursor") || null);
  },
  { immediate: true },
);
</script>

<template>
  <section class="d-flex flex-column ga-3">
    <h2>{{ t("community.conflicts") }}</h2>
    <CommunityProjection
      :namespace="namespace"
      path="/metadata-catalog/curation/identity-conflicts/index"
      :label="t('community.conflicts')"
      @ready="load(param('conflict_cursor') || null)"
    />
    <div class="d-flex flex-wrap ga-2 align-center">
      <ZATextField
        v-model="provider"
        :label="t('scan.section-providers')"
        @keyup.enter="applyFilters"
      />
      <ZATextField
        v-model="platform"
        :label="t('common.platform')"
        @keyup.enter="applyFilters"
      />
      <ZATextField
        v-model="since"
        type="datetime-local"
        :label="t('intelligence.start')"
      />
      <ZATextField
        v-model="until"
        type="datetime-local"
        :label="t('intelligence.end')"
      />
      <ZASelect
        v-model="kind"
        :label="t('common.kind')"
        :items="[
          { value: '', title: t('common.all') },
          { value: 'description', title: t('settings.description') },
          { value: 'evidence', title: t('community.evidence') },
          { value: 'provider_collision', title: t('scan.section-providers') },
          {
            value: 'identity_multiplicity',
            title: t('intelligence.ambiguous'),
          },
        ]"
      />
      <ZASelect
        v-model="status"
        :label="t('intelligence.status')"
        :items="[
          { value: '', title: t('common.all') },
          { value: 'unreviewed', title: t('community.status-unreviewed') },
          { value: 'conflicted', title: t('intelligence.conflict') },
          { value: 'confirmed', title: t('intelligence.confirmed') },
          { value: 'not_conflict', title: t('community.review-not-conflict') },
          { value: 'unknown', title: t('intelligence.unavailable') },
        ]"
      />
      <ZASelect
        v-model="risk"
        :label="t('community.risk')"
        :items="[
          { value: '', title: t('common.all') },
          { value: 'potential', title: t('community.risk-potential') },
          { value: 'unknown', title: t('intelligence.unavailable') },
        ]"
      />
      <ZASelect
        v-model="sort"
        :label="t('intelligence.sort')"
        :items="[
          { value: 'oldest', title: `${t('intelligence.date')} ↑` },
          { value: 'newest', title: `${t('intelligence.date')} ↓` },
          { value: 'priority', title: t('community.review-priority') },
        ]"
      />
      <ZABtn :loading="loading" @click="applyFilters">{{
        t("common.filter")
      }}</ZABtn>
    </div>
    <p>
      {{ t("community.priority-explanation") }}
    </p>
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <p v-if="loading && !page">{{ t("common.loading-ellipsis") }}</p>
    <p v-else-if="page && page.state !== 'ready'">
      {{ t("intelligence.unavailable") }}
    </p>
    <p v-else-if="page && !page.items.length">{{ t("common.no-results") }}</p>
    <CommunitySelection
      v-if="page?.state === 'ready'"
      ref="selectionRef"
      target="conflict"
      :namespace="namespace"
      :filters="selectionFilters"
      :page-ids="pageIds"
      @membership="selected = $event"
      @availability="canToggle = $event"
    />
    <CommunityResults :split="split && !!detail">
      <div
        v-for="item in page?.items"
        :key="item.source + item.id"
        class="d-flex flex-column ga-1"
      >
        <ZACheckbox
          v-if="canToggle"
          :model-value="selected[`${item.source}:${item.id}`] ?? false"
          :aria-label="
            t('intelligence.choose', {
              name: item.catalog_id ?? item.provider_value ?? item.id,
            })
          "
          @update:model-value="
            selectionRef?.toggle(`${item.source}:${item.id}`)
          "
        />
        <strong
          >{{
            item.kind === "description"
              ? t("settings.description")
              : item.kind === "evidence"
                ? t("community.evidence")
                : item.kind === "provider_collision"
                  ? `${t("scan.section-providers")} · ${t("intelligence.conflict")}`
                  : t("intelligence.ambiguous")
          }}
          · {{ item.catalog_id ?? item.provider_value ?? item.id }}</strong
        >
        <span
          >{{ item.provider }} · {{ item.platform }} ·
          {{
            item.review_status === "unreviewed"
              ? t("community.status-unreviewed")
              : item.review_status === "confirmed"
                ? t("intelligence.confirmed")
                : item.review_status === "not_conflict"
                  ? t("community.review-not-conflict")
                  : item.review_status === "conflicted"
                    ? t("intelligence.conflict")
                    : t("intelligence.unavailable")
          }}
          · {{ t("intelligence.unavailable") }}</span
        >
        <span v-if="item.reason">{{ item.reason }}</span>
        <span
          >{{ t("community.review-priority") }}: {{ item.priority }} ·
          {{ t("community.risk") }}:
          {{
            item.risk === "potential"
              ? t("community.risk-potential")
              : t("intelligence.unavailable")
          }}</span
        >
        <span>{{ t(`community.risk-basis-${item.risk_basis}`) }}</span>
        <CommunityConflictFacts
          :namespace="namespace"
          :source-key="`${item.source}:${item.id}`"
          :revision="item.revision"
          :generation-id="page?.generation_id ?? null"
        />
        <ZABtn
          v-if="item.source === 'identity'"
          size="small"
          variant="text"
          @click="open(item.id)"
          >{{ t("common.details") }}</ZABtn
        >
        <CommunityConflictNavigation
          v-else
          :source="item.source"
          :id="item.id"
        />
      </div>
      <template #detail>
        <div v-if="detail" class="d-flex flex-column ga-2">
          <h3>{{ t("common.details") }} · {{ detail.group.provider }}</h3>
          <p>{{ detail.group.review_status }} · {{ detail.group.revision }}</p>
          <p
            v-for="member in detail.items"
            :key="member.catalog_id + member.provider_value"
          >
            {{ member.catalog_id }} · {{ member.provider_value }}
          </p>
          <ZABtn
            v-if="detail.next_after"
            size="small"
            variant="text"
            @click="open(detail.group.id, detail.next_after)"
            >{{ t("common.next-page") }}</ZABtn
          >
          <template v-if="scopes.includes('users.write')">
            <ZATextField
              v-model="reason"
              :label="t('community.review-reason')"
            />
            <div class="d-flex flex-wrap ga-2">
              <ZABtn
                :disabled="!reason.trim()"
                :loading="loading"
                @click="
                  review('confirmed', t('community.review-confirm-conflict'))
                "
                >{{ t("community.review-confirm-conflict") }}</ZABtn
              >
              <ZABtn
                :disabled="!reason.trim()"
                :loading="loading"
                @click="
                  review('not_conflict', t('community.review-not-conflict'))
                "
                >{{ t("community.review-not-conflict") }}</ZABtn
              >
            </div>
          </template>
          <ZABtn variant="text" @click="detail = null">{{
            t("common.close")
          }}</ZABtn>
        </div>
      </template>
    </CommunityResults>
    <div class="d-flex ga-2">
      <ZABtn
        variant="text"
        :loading="loading"
        @click="load(param('conflict_cursor') || null)"
        >{{ t("common.refresh") }}</ZABtn
      >
      <ZABtn
        v-if="cursor"
        variant="text"
        @click="
          router.replace({
            query: { ...route.query, conflict_cursor: undefined },
          })
        "
        >{{ t("common.first-page") }}</ZABtn
      >
      <ZABtn
        v-if="page?.next_cursor"
        variant="text"
        @click="
          router.replace({
            query: { ...route.query, conflict_cursor: page.next_cursor },
          })
        "
        >{{ t("common.next-page") }}</ZABtn
      >
    </div>
  </section>
</template>
