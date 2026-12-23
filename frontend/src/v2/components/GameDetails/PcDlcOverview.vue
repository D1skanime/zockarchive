<script setup lang="ts">
import { ZABtn, ZADialog } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { DetailedRomSchema, PcComponentSchema } from "@/__generated__";
import { FRONTEND_RESOURCES_PATH, formatBytes, toBrowserLocale } from "@/utils";
import LocalizedDescriptionEditor from "@/v2/components/GameDetails/LocalizedDescriptionEditor.vue";
import MetadataCatalogLinkControls from "@/v2/components/GameDetails/MetadataCatalogLinkControls.vue";
import ScreenshotsTab from "@/v2/components/GameDetails/ScreenshotsTab.vue";
import { resolveDescription } from "@/v2/composables/useManualDescription";

interface Props {
  parent: DetailedRomSchema;
  component: PcComponentSchema;
  canEdit: boolean;
}

const props = defineProps<Props>();
const emit = defineEmits<{ (event: "refresh"): void }>();

const { t, locale } = useI18n();
const descriptionEditorOpen = ref(false);
const description = computed(() => {
  const metadata = props.component.component_metadata;
  return resolveDescription({
    manualMetadata: metadata?.manual_metadata,
    steamMetadata: metadata?.steam_metadata,
    catalogDescription: props.component.catalog_resolution?.description,
    catalogDescriptions:
      props.component.catalog_resolution?.localized_descriptions,
    locale: locale.value,
    provider: "steam",
  });
});
const overviewMedia = computed(() =>
  (props.component.owned_media ?? [])
    .flatMap((item) =>
      (item.placements ?? [])
        .filter(
          (placement) =>
            placement.media_id === item.id &&
            placement.surface === "overview" &&
            placement.position >= 0,
        )
        .map((placement) => ({ item, placement })),
    )
    .toSorted((a, b) => a.placement.position - b.placement.position)
    .map(({ item }) => ({
      url: `${FRONTEND_RESOURCES_PATH}/${item.owned_path}`,
    })),
);
const pcMetadata = computed(() => props.component.component_metadata);
const releaseDate = computed(() => {
  const timestamp = pcMetadata.value?.pc_release_date;
  if (!timestamp) return null;
  return new Date(Number(timestamp) * 1000).toLocaleDateString(
    toBrowserLocale(locale.value),
    { day: "2-digit", month: "short", year: "numeric" },
  );
});
const manifestSize = computed(() =>
  props.component.manifest_members.reduce(
    (total, member) => total + member.size_bytes,
    0,
  ),
);

watch(
  () => [props.parent.id, props.component.id],
  () => {
    descriptionEditorOpen.value = false;
  },
);
</script>

<template>
  <section class="pc-dlc-overview">
    <div class="pc-dlc-overview__summary-row">
      <div class="flex-grow-1 pc-dlc-overview__description">
        <p
          v-if="description.text"
          class="pc-dlc-overview__summary"
          :lang="description.resolvedLocale ?? undefined"
        >
          {{ description.text }}
        </p>
      </div>
      <ZABtn
        v-if="canEdit"
        data-testid="pc-dlc-description-edit"
        size="large"
        icon="mdi-pencil-outline"
        :aria-label="t('common.edit')"
        variant="text"
        @click="descriptionEditorOpen = true"
      />
    </div>
    <ZADialog v-model="descriptionEditorOpen" scroll-content>
      <template #header>{{ t("rom.description-editor") }}</template>
      <template #content>
        <LocalizedDescriptionEditor
          :rom-id="parent.id"
          :component-id="component.id"
          :expected-version="component.updated_at"
          :manual-metadata="component.component_metadata?.manual_metadata"
          :steam-metadata="component.component_metadata?.steam_metadata"
          :catalog-description="component.catalog_resolution?.description"
          :catalog-descriptions="
            component.catalog_resolution?.localized_descriptions
          "
          provider="steam"
          @saved="
            () => {
              descriptionEditorOpen = false;
              emit('refresh');
            }
          "
        />
      </template>
    </ZADialog>
    <MetadataCatalogLinkControls
      :component-id="component.id"
      :link="component.catalog_link"
      @changed="emit('refresh')"
    />
    <dl class="pc-dlc-overview__facts">
      <div v-if="releaseDate" class="pc-dlc-overview__fact">
        <dt>{{ t("rom.pc-release") }}</dt>
        <dd>{{ releaseDate }}</dd>
      </div>
      <div v-if="pcMetadata?.main_developer" class="pc-dlc-overview__fact">
        <dt>{{ t("rom.main-developer") }}</dt>
        <dd>{{ pcMetadata.main_developer }}</dd>
      </div>
      <div v-if="pcMetadata?.publishers?.length" class="pc-dlc-overview__fact">
        <dt>{{ t("rom.publishers") }}</dt>
        <dd>{{ pcMetadata.publishers.join(", ") }}</dd>
      </div>
      <div v-if="pcMetadata?.themes?.length" class="pc-dlc-overview__fact">
        <dt>{{ t("rom.themes") }}</dt>
        <dd>{{ pcMetadata.themes.join(", ") }}</dd>
      </div>
      <div class="pc-dlc-overview__fact">
        <dt>{{ t("rom.file") }}</dt>
        <dd>{{ component.relative_path }}</dd>
      </div>
      <div class="pc-dlc-overview__fact">
        <dt>{{ t("rom.files") }}</dt>
        <dd>{{ component.manifest_members.length }}</dd>
      </div>
      <div class="pc-dlc-overview__fact">
        <dt>{{ t("common.size") }}</dt>
        <dd>{{ formatBytes(manifestSize) }}</dd>
      </div>
    </dl>
    <section
      v-if="overviewMedia.length > 0"
      data-testid="pc-dlc-overview-media"
      class="pc-dlc-overview__media"
    >
      <ScreenshotsTab :screenshots="overviewMedia" layout="overview" />
    </section>
  </section>
</template>

<style scoped>
.pc-dlc-overview {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-4);
}

.pc-dlc-overview__description {
  min-width: 0;
  overflow-wrap: anywhere;
}

.pc-dlc-overview__summary {
  white-space: pre-line;
  margin: 0;
  color: var(--r-color-fg-secondary);
  font-size: var(--r-font-size-md);
  line-height: var(--r-line-height-normal);
}

.pc-dlc-overview__summary-row {
  display: flex;
  align-items: flex-start;
  gap: var(--r-space-2);
}

.pc-dlc-overview__facts {
  display: flex;
  flex-wrap: wrap;
  gap: var(--r-space-6);
  margin: 0;
}

.pc-dlc-overview__fact {
  min-width: 0;
}

.pc-dlc-overview__fact dt {
  color: var(--r-color-fg-muted);
  font-size: var(--r-font-size-sm);
  font-weight: var(--r-font-weight-semibold);
}

.pc-dlc-overview__fact dd {
  margin: var(--r-space-1) 0 0;
  color: var(--r-color-fg-secondary);
  font-size: var(--r-font-size-md);
  overflow-wrap: anywhere;
}

.pc-dlc-overview__media {
  width: 100%;
}
</style>
