<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { onMounted, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { CatalogGenerationResponse } from "@/__generated__";
import { configApi } from "@/services/api/config";
import SettingsSection from "@/v2/components/Settings/SettingsSection.vue";

const { t } = useI18n();
const generations = ref<CatalogGenerationResponse[]>([]);
const busy = ref(false);
const activating = ref<number | null>(null);

async function loadGenerations() {
  busy.value = true;
  try {
    const { data } = await configApi.get<CatalogGenerationResponse[]>(
      "/metadata-catalog/generations",
    );
    generations.value = data;
  } finally {
    busy.value = false;
  }
}

async function activate(generation: CatalogGenerationResponse) {
  activating.value = generation.id;
  try {
    await configApi.post(
      `/metadata-catalog/generations/${generation.id}/activate`,
    );
    await loadGenerations();
  } finally {
    activating.value = null;
  }
}

onMounted(() => void loadGenerations());
</script>

<template>
  <SettingsSection
    :title="t('settings.metadata-catalogs')"
    icon="mdi-database-lock-outline"
  >
    <div class="d-flex flex-column ga-3 pa-4">
      <div
        v-for="generation in generations"
        :key="generation.id"
        class="d-flex flex-wrap align-center justify-space-between ga-3"
      >
        <div class="d-flex flex-column">
          <strong>{{ generation.state }}</strong>
          <span
            >{{ generation.entry_count }} ·
            {{ generation.manifest_digest }}</span
          >
          <span>{{ generation.namespace }}</span>
          <span>{{ generation.source_label }}</span>
          <span>{{ generation.trust_level }}</span>
        </div>
        <ZABtn
          v-if="generation.state !== 'active'"
          size="small"
          :loading="activating === generation.id"
          :disabled="busy"
          @click="activate(generation)"
        >
          {{ t("common.save") }}
        </ZABtn>
      </div>
      <p v-if="!busy && generations.length === 0" class="ma-0">
        {{ t("common.no-results") }}
      </p>
      <ZABtn
        size="small"
        variant="text"
        :loading="busy"
        @click="loadGenerations"
      >
        {{ t("common.refresh") }}
      </ZABtn>
    </div>
  </SettingsSection>
</template>
