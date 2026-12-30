<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type { CatalogCoverageResponse } from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityProjection from "@/v2/components/Community/CommunityProjection.vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";

const props = defineProps<{ namespace: string }>();
const emit = defineEmits<{ open: [platform: string | null, locale: string] }>();
const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const locales = [
  "bg-BG",
  "cs-CZ",
  "de-DE",
  "en-GB",
  "en-US",
  "es-ES",
  "fr-FR",
  "hu-HU",
  "it-IT",
  "ja-JP",
  "ko-KR",
  "pl-PL",
  "pt-BR",
  "ro-RO",
  "ru-RU",
  "tr-TR",
  "zh-CN",
  "zh-TW",
];
const page = ref<CatalogCoverageResponse | null>(null);
const loading = ref(false);
const error = ref("");
let sequence = 0;
async function load(after = 0, generation?: number | null) {
  const request = ++sequence;
  loading.value = true;
  error.value = "";
  page.value = null;
  try {
    const result = (
      await configApi.get<CatalogCoverageResponse>(
        "/metadata-catalog/curation/coverage",
        {
          params: {
            namespace: props.namespace,
            after_id: after,
            generation_id: generation ?? undefined,
            limit: 50,
          },
        },
      )
    ).data;
    if (request === sequence) page.value = result;
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  } finally {
    if (request === sequence) loading.value = false;
  }
}
watch(
  () => [
    props.namespace,
    route.query.coverage_after,
    route.query.coverage_generation,
  ],
  () => {
    const after = Number(route.query.coverage_after || 0);
    const generation = Number(route.query.coverage_generation || 0);
    void load(
      Number.isSafeInteger(after) &&
        after > 0 &&
        Number.isSafeInteger(generation) &&
        generation > 0
        ? after
        : 0,
      generation || null,
    );
  },
  { immediate: true },
);
</script>

<template>
  <section class="d-flex flex-column ga-3">
    <h2>{{ t("community.translations") }}</h2>
    <CommunityProjection
      :namespace="namespace"
      path="/metadata-catalog/curation/coverage"
      :label="t('community.translations')"
      @ready="
        load(
          Number(route.query.coverage_after || 0),
          Number(route.query.coverage_generation || 0) || null,
        )
      "
    />
    <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
    <p v-if="loading && !page">{{ t("common.loading-ellipsis") }}</p>
    <p v-else-if="page && page.state !== 'ready'">
      {{ t("intelligence.unavailable") }}
    </p>
    <p v-else-if="page && !page.items.length">{{ t("common.no-results") }}</p>
    <div
      v-for="row in page?.items"
      :key="row.platform ?? '__missing__'"
      class="d-flex flex-column ga-2"
    >
      <h3>
        {{ row.platform ?? t("intelligence.unavailable") }} · {{ row.total }}
      </h3>
      <div class="d-flex flex-wrap ga-2">
        <ZABtn
          v-for="locale in locales"
          :key="locale"
          size="small"
          variant="text"
          @click="emit('open', row.platform, locale)"
        >
          {{ locale }} · {{ row.descriptions[locale] ?? 0 }} / {{ row.total }}
        </ZABtn>
      </div>
    </div>
    <div class="d-flex ga-2">
      <ZABtn
        variant="text"
        :loading="loading"
        @click="
          load(
            Number(route.query.coverage_after || 0),
            Number(route.query.coverage_generation || 0) || null,
          )
        "
        >{{ t("common.refresh") }}</ZABtn
      >
      <ZABtn
        v-if="route.query.coverage_after"
        variant="text"
        @click="
          router.replace({
            query: {
              ...route.query,
              coverage_after: undefined,
              coverage_generation: undefined,
            },
          })
        "
        >{{ t("common.first-page") }}</ZABtn
      >
      <ZABtn
        v-if="page?.next_after_id"
        variant="text"
        @click="
          router.replace({
            query: {
              ...route.query,
              coverage_after: String(page.next_after_id),
              coverage_generation: String(page.generation_id),
            },
          })
        "
        >{{ t("common.next-page") }}</ZABtn
      >
    </div>
  </section>
</template>
