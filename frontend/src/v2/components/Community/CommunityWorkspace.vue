<script setup lang="ts">
import { ZAAlert, ZABtn, ZACard, ZASelect } from "@v2/lib";
import { computed, onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  CatalogCurationStatusResponse,
  CatalogGenerationResponse,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityCatalog from "@/v2/components/Community/CommunityCatalog.vue";
import CommunityConflicts from "@/v2/components/Community/CommunityConflicts.vue";
import CommunityContributions from "@/v2/components/Community/CommunityContributions.vue";
import CommunityCoverage from "@/v2/components/Community/CommunityCoverage.vue";
import CommunityEvidence from "@/v2/components/Community/CommunityEvidence.vue";
import CommunityJobHistory from "@/v2/components/Community/CommunityJobHistory.vue";
import CommunityPackageHistory from "@/v2/components/Community/CommunityPackageHistory.vue";

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const status = ref<CatalogCurationStatusResponse | null>(null);
const generations = ref<CatalogGenerationResponse[]>([]);
const loading = ref(false);
const error = ref(false);
const tabs = [
  "overview",
  "catalog",
  "translations",
  "contributions",
  "conflicts",
  "evidence",
  "packages",
] as const;
const activeGeneration = computed(() =>
  generations.value.find(
    (g) => g.state === "active" && g.namespace === namespace.value,
  ),
);
const tab = computed(() => {
  const value = route.query.tab;
  return typeof value === "string" && tabs.some((item) => item === value)
    ? value
    : "overview";
});
const split = computed(() => route.query.mode === "split");
function setMode(value: boolean) {
  void router.replace({
    query: { ...route.query, mode: value ? "split" : undefined },
  });
}
function selectTab(value: string) {
  void router.replace({ query: { ...route.query, tab: value } });
}
function openMissing(platform: string | null, locale: string) {
  void router.replace({
    query: {
      ...route.query,
      tab: "catalog",
      platform: platform ?? undefined,
      platform_missing: platform === null ? "1" : undefined,
      locale,
      missing: "1",
      catalog_cursor: undefined,
    },
  });
}
const namespaces = computed(() => [
  ...new Set(
    generations.value
      .filter((g) => g.state === "active")
      .map((g) => g.namespace),
  ),
]);
const namespace = computed({
  get: () =>
    typeof route.query.namespace === "string"
      ? route.query.namespace
      : (namespaces.value[0] ?? ""),
  set: (value: string) => {
    void router.replace({
      query: {
        ...route.query,
        namespace: value || undefined,
        catalog_cursor: undefined,
        contribution_cursor: undefined,
        conflict_cursor: undefined,
        catalog_selection: undefined,
        contribution_selection: undefined,
        conflict_selection: undefined,
        catalog_job: undefined,
        contribution_job: undefined,
        conflict_job: undefined,
        coverage_after: undefined,
        coverage_generation: undefined,
        evidence_generation: undefined,
        evidence_cursor: undefined,
      },
    });
  },
});
async function load() {
  loading.value = true;
  error.value = false;
  try {
    status.value = (
      await configApi.get<CatalogCurationStatusResponse>(
        "/metadata-catalog/curation/status",
      )
    ).data;
    if (status.value.enabled && status.value.can_curate) {
      generations.value = (
        await configApi.get<CatalogGenerationResponse[]>(
          "/metadata-catalog/generations",
        )
      ).data;
    }
  } catch {
    error.value = true;
  } finally {
    loading.value = false;
  }
}
onMounted(load);
</script>

<template>
  <main class="d-flex flex-column ga-4 pa-4">
    <header>
      <h1>{{ t("community.title") }}</h1>
      <p>{{ t("settings.metadata-catalog-personal-precedence") }}</p>
    </header>
    <ZAAlert v-if="error" type="error">{{
      t("intelligence.load-error")
    }}</ZAAlert>
    <ZAAlert
      v-else-if="status && (!status.enabled || !status.can_curate)"
      type="warning"
      >{{ t("settings.metadata-catalog-curation-restricted") }}</ZAAlert
    >
    <ZACard
      v-if="status?.enabled && status.can_curate"
      class="pa-4 d-flex flex-column ga-4"
    >
      <ZASelect
        v-model="namespace"
        :label="t('settings.metadata-catalogs')"
        :items="namespaces"
      />
      <nav class="d-flex flex-wrap ga-2" :aria-label="t('community.title')">
        <ZABtn
          v-for="item in tabs"
          :key="item"
          :variant="tab === item ? 'flat' : 'text'"
          @click="selectTab(item)"
        >
          {{ t(`community.${item}`) }}
        </ZABtn>
      </nav>
      <div
        v-if="
          ['catalog', 'contributions', 'conflicts', 'evidence'].includes(tab)
        "
        class="d-flex flex-wrap ga-2"
      >
        <ZABtn :variant="split ? 'text' : 'flat'" @click="setMode(false)">{{
          t("intelligence.list-only")
        }}</ZABtn>
        <ZABtn :variant="split ? 'flat' : 'text'" @click="setMode(true)">{{
          t("intelligence.split")
        }}</ZABtn>
      </div>
      <div
        v-if="namespace && tab === 'overview'"
        class="d-flex flex-column ga-3"
      >
        <h2>{{ t("community.overview") }}</h2>
        <p v-if="activeGeneration">
          {{ activeGeneration.source_label }} · {{ t("intelligence.active") }}
        </p>
        <div class="d-flex flex-wrap ga-2">
          <ZABtn
            v-for="item in tabs.slice(1)"
            :key="item"
            variant="text"
            @click="selectTab(item)"
            >{{ t(`community.${item}`) }}</ZABtn
          >
        </div>
        <CommunityJobHistory />
      </div>
      <CommunityCatalog
        v-else-if="namespace && tab === 'catalog'"
        :namespace="namespace"
        :split="split"
      />
      <CommunityCoverage
        v-else-if="namespace && tab === 'translations'"
        :namespace="namespace"
        @open="openMissing"
      />
      <CommunityContributions
        v-else-if="namespace && tab === 'contributions'"
        :namespace="namespace"
        :split="split"
      />
      <CommunityConflicts
        v-else-if="namespace && tab === 'conflicts'"
        :namespace="namespace"
        :split="split"
      />
      <CommunityEvidence
        v-else-if="namespace && tab === 'evidence'"
        :namespace="namespace"
        :split="split"
        :generations="generations"
      />
      <CommunityPackageHistory
        v-else-if="namespace && tab === 'packages'"
        :namespace="namespace"
      />
      <p v-else>{{ t("intelligence.unavailable") }}</p>
    </ZACard>
    <ZABtn variant="text" :loading="loading" @click="load">{{
      t("common.refresh")
    }}</ZABtn>
  </main>
</template>
