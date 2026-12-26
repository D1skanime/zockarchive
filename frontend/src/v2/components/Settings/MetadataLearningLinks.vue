<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { configApi } from "@/services/api/config";
import { learningReasonKey } from "@/v2/components/MatchRom/types";
import SettingsSection from "@/v2/components/Settings/SettingsSection.vue";

interface LearnedLink {
  id: number;
  source_context: string;
  provider: string;
  provider_id: string;
  reason: string;
}

interface LearnedLinksPage {
  items: LearnedLink[];
  total: number;
  limit: number;
  offset: number;
}

const PAGE_SIZE = 50;
const { t } = useI18n();
const links = ref<LearnedLink[]>([]);
const busy = ref(false);
const offset = ref(0);
const total = ref(0);

async function loadLinks(nextOffset = offset.value) {
  busy.value = true;
  try {
    const { data } = await configApi.get<LearnedLinksPage>(
      "/metadata-learning/links",
      { params: { limit: PAGE_SIZE, offset: nextOffset } },
    );
    links.value = data.items;
    total.value = data.total;
    offset.value = data.offset;
  } finally {
    busy.value = false;
  }
}

async function revoke(link: LearnedLink) {
  await configApi.delete(`/metadata-learning/links/${link.id}`);
  const priorOffset =
    links.value.length === 1
      ? Math.max(0, offset.value - PAGE_SIZE)
      : offset.value;
  await loadLinks(priorOffset);
}

function localizedReason(reason: string) {
  const key = learningReasonKey(reason);
  return key ? t(key) : reason;
}

onMounted(() => void loadLinks());
</script>

<template>
  <SettingsSection
    :title="t('rom.learning-reason-learned-from-correction')"
    icon="mdi-school-outline"
  >
    <div class="r-v2-learning-links">
      <p>
        {{ t("settings.metadata-catalog-personal-precedence") }}
      </p>
      <p>
        {{ t("settings.metadata-catalog-revocation-boundary") }}
      </p>
      <p v-if="!busy && links.length === 0">
        {{ t("common.no-results") }}
      </p>
      <article
        v-for="link in links"
        :key="link.id"
        class="r-v2-learning-links__row"
      >
        <div>
          <strong>{{ link.source_context }}</strong>
          <span>{{ link.provider }}: {{ link.provider_id }}</span>
          <small>{{ localizedReason(link.reason) }}</small>
        </div>
        <ZABtn variant="text" size="small" @click="revoke(link)">
          {{ t("common.delete") }}
        </ZABtn>
      </article>
      <div
        v-if="total > PAGE_SIZE"
        class="d-flex align-center justify-space-between ga-3 pt-3"
      >
        <ZABtn
          variant="text"
          size="small"
          :disabled="busy || offset === 0"
          prepend-icon="mdi-chevron-left"
          @click="loadLinks(Math.max(0, offset - PAGE_SIZE))"
        >
          {{ t("common.previous-page") }}
        </ZABtn>
        <span>
          {{ t("common.page") }} {{ Math.floor(offset / PAGE_SIZE) + 1 }}
        </span>
        <ZABtn
          variant="text"
          size="small"
          :disabled="busy || offset + links.length >= total"
          append-icon="mdi-chevron-right"
          @click="loadLinks(offset + PAGE_SIZE)"
        >
          {{ t("common.next-page") }}
        </ZABtn>
      </div>
    </div>
  </SettingsSection>
</template>

<style scoped>
.r-v2-learning-links {
  padding: 12px 16px;
}
.r-v2-learning-links p {
  margin: 0;
  color: var(--r-color-fg-muted);
}
.r-v2-learning-links__row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px solid var(--r-color-border);
}
.r-v2-learning-links__row:last-child {
  border-bottom: 0;
}
.r-v2-learning-links__row div {
  display: grid;
  min-width: 0;
}
.r-v2-learning-links__row span,
.r-v2-learning-links__row small {
  color: var(--r-color-fg-muted);
}
</style>
