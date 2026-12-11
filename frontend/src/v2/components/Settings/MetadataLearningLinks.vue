<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import { configApi } from "@/services/api/config";
import SettingsSection from "@/v2/components/Settings/SettingsSection.vue";

interface LearnedLink {
  id: number;
  source_context: string;
  provider: string;
  provider_id: string;
  explanation: string;
}

const { t } = useI18n();
const links = ref<LearnedLink[]>([]);
const busy = ref(false);

async function loadLinks() {
  busy.value = true;
  try {
    const { data } = await configApi.get<LearnedLink[]>(
      "/metadata-learning/links",
    );
    links.value = data;
  } finally {
    busy.value = false;
  }
}

async function revoke(link: LearnedLink) {
  await configApi.delete(`/metadata-learning/links/${link.id}`);
  links.value = links.value.filter(({ id }) => id !== link.id);
}

onMounted(() => void loadLinks());
</script>

<template>
  <SettingsSection
    :title="t('rom.learning-reason-learned-from-correction')"
    icon="mdi-school-outline"
  >
    <div class="r-v2-learning-links">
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
          <small>{{ link.explanation }}</small>
        </div>
        <ZABtn variant="text" size="small" @click="revoke(link)">
          {{ t("common.delete") }}
        </ZABtn>
      </article>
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
