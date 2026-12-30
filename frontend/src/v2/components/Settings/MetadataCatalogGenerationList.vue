<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { CatalogGenerationResponse } from "@/__generated__";
import { configApi } from "@/services/api/config";
import MetadataCatalogCommunityWithdrawals from "@/v2/components/Settings/MetadataCatalogCommunityWithdrawals.vue";
import { useSnackbar } from "@/v2/composables/useSnackbar";

const props = defineProps<{ refreshKey: number; canCurate: boolean }>();
const { t } = useI18n();
const snackbar = useSnackbar();
const generations = ref<CatalogGenerationResponse[]>([]);
const busy = ref(false);
const activating = ref<number | null>(null);

function errorText(error: unknown) {
  return error instanceof Error ? error.message : String(error);
}

async function load() {
  busy.value = true;
  try {
    generations.value = (
      await configApi.get<CatalogGenerationResponse[]>(
        "/metadata-catalog/generations",
      )
    ).data;
  } catch (error) {
    snackbar.error(errorText(error));
  } finally {
    busy.value = false;
  }
}

async function activate(generation: CatalogGenerationResponse) {
  activating.value = generation.id;
  try {
    await configApi.post(
      `/metadata-catalog/generations/${generation.id}/${
        generation.state === "retired" ? "rollback" : "activate"
      }`,
    );
    await load();
    snackbar.success("Catalog generation activated.");
  } catch (error) {
    snackbar.error(errorText(error));
  } finally {
    activating.value = null;
  }
}

watch(() => props.refreshKey, load, { immediate: true });
</script>

<template>
  <section
    class="d-flex flex-column ga-3"
    aria-labelledby="catalog-generations-title"
  >
    <h3 id="catalog-generations-title" class="text-subtitle-1">
      Staged catalog generations
    </h3>
    <p class="ma-0 text-medium-emphasis">
      {{ t("settings.metadata-catalog-personal-precedence") }}
    </p>
    <div
      v-for="generation in generations"
      :key="generation.id"
      class="d-flex flex-wrap align-center justify-space-between ga-3"
    >
      <div class="d-flex flex-column">
        <strong>{{ generation.state }}</strong>
        <span
          >{{ generation.entry_count }} · {{ generation.manifest_digest }}</span
        >
        <span>
          {{ generation.namespace }} · {{ generation.source_label }} ·
          {{
            generation.trust_level === "official"
              ? t("settings.metadata-catalog-official-package")
              : t("common.local")
          }}
        </span>
      </div>
      <ZABtn
        v-if="generation.state !== 'active'"
        size="small"
        :loading="activating === generation.id"
        :disabled="busy"
        @click="activate(generation)"
      >
        {{ generation.state === "retired" ? "Rollback" : "Activate" }}
      </ZABtn>
      <MetadataCatalogCommunityWithdrawals
        :generation-id="generation.id"
        :namespace="generation.namespace"
        :can-curate="canCurate"
        :active="generation.state === 'active'"
      />
    </div>
    <p v-if="!busy && generations.length === 0" class="ma-0">
      {{ t("common.no-results") }}
    </p>
    <ZABtn size="small" variant="text" :loading="busy" @click="load">
      {{ t("common.refresh") }}
    </ZABtn>
  </section>
</template>
