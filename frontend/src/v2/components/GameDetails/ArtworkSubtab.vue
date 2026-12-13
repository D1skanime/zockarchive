<script setup lang="ts">
import {
  ZABtn,
  ZACarousel,
  ZADropzone,
  ZAEmptyState,
  ZASkeletonBlock,
  ZATooltip,
} from "@v2/lib";
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import MediaManagementAction from "@/v2/components/GameDetails/MediaManagementAction.vue";
import MediaManagementCard from "@/v2/components/GameDetails/MediaManagementCard.vue";
import MediaUploadControl from "@/v2/components/GameDetails/MediaUploadControl.vue";
import { useArtworkMedia } from "@/v2/components/GameDetails/useArtworkMedia";
import { useBreakpoint } from "@/v2/composables/useBreakpoint";
import { useCan } from "@/v2/composables/useCan";
import { useResponsiveColumns } from "@/v2/composables/useResponsiveColumns";
import storeRoms, {
  type DetailedRom,
} from "@/v2/data/adapters/legacy/stores/roms";

const props = defineProps<{ rom: DetailedRom }>();
const { t } = useI18n();
const romsStore = storeRoms();
const scope = { kind: "rom", id: props.rom.id } as const;
const canManage = useCan("rom.edit", scope);
const canRefresh = useCan("rom.refresh", scope);
const uploadDropzone = ref<InstanceType<typeof ZADropzone> | null>(null);
const gallery = ref<HTMLElement | null>(null);
const { wide1, wide2 } = useBreakpoint();
const { columns } = useResponsiveColumns(gallery, {
  cardWidth: 200,
  gap: 12,
  maxColumns: () => (wide1.value ? (wide2.value ? 5 : 4) : Infinity),
});
const surfaces = ["overview", "background"] as const;
async function refreshCanonical() {
  await romsStore.refreshRom(props.rom.id);
}
const {
  artworkUrls,
  deleteArtwork,
  hasPlacement,
  lightboxIndex,
  lightboxOpen,
  mediaContentUrl,
  mediaProvenance,
  mutatingId,
  ownedArtwork,
  refreshProviderArtwork,
  refreshing,
  togglePlacement,
  uploadArtwork,
  uploadProgress,
  uploading,
} = useArtworkMedia({ rom: () => props.rom, refreshCanonical });
</script>

<template>
  <div class="r-v2-art">
    <section class="r-v2-art__section" aria-labelledby="artwork-heading">
      <header class="r-v2-art__head">
        <div>
          <h3 id="artwork-heading" class="r-v2-art__title">
            {{ t("rom.artwork-and-backgrounds") }}
          </h3>
          <p class="r-v2-art__subtitle">{{ t("rom.owned-media-hint") }}</p>
        </div>
        <div v-if="canManage || canRefresh" class="r-v2-art__header-actions">
          <ZATooltip :text="t('common.refresh')"
            ><ZABtn
              v-if="canRefresh"
              icon="mdi-refresh"
              :loading="refreshing"
              :disabled="uploading"
              :aria-label="t('common.refresh')"
              @click="refreshProviderArtwork"
          /></ZATooltip>
          <MediaUploadControl
            :available="canManage"
            :loading="uploading"
            :disabled="uploading"
            :label="t('rom.upload-artwork')"
            :hint="t('rom.owned-media-image-hint')"
            @upload="uploadDropzone?.open()"
          />
        </div>
      </header>
      <ZADropzone
        ref="uploadDropzone"
        class="r-v2-art__upload"
        :title="t('rom.upload-artwork')"
        :hint="t('rom.owned-media-image-hint')"
        :input-label="t('rom.upload-artwork')"
        accept="image/*"
        multiple
        :disabled="uploading || !canManage"
        @files="uploadArtwork"
      />
      <p
        v-for="(progress, name) in uploadProgress"
        :key="name"
        class="r-v2-art__progress"
      >
        {{ name }} {{ progress }}%
      </p>
    </section>
    <section
      class="r-v2-art__section"
      aria-labelledby="artwork-candidates-heading"
    >
      <h3 id="artwork-candidates-heading" class="r-v2-art__title">
        {{ t("rom.artwork") }}
      </h3>
      <ZAEmptyState
        v-if="ownedArtwork.length === 0"
        icon="mdi-image-off-outline"
        :title="t('rom.artwork-empty')"
      />
      <ul
        v-else
        ref="gallery"
        class="r-v2-art__grid"
        :style="{ '--za-shot-columns': columns }"
      >
        <li v-for="(item, index) in ownedArtwork" :key="item.id">
          <MediaManagementCard
            :url="mediaContentUrl(item.id)"
            :label="t('rom.artwork-open', { name: item.display_label })"
            preview-fit="contain"
            @preview="
              lightboxIndex = index;
              lightboxOpen = true;
            "
          >
            <span class="za-shot__source">{{ item.display_label }}</span>
            <span class="za-shot__source">{{ mediaProvenance(item) }}</span>
            <div class="za-shot__badges d-flex flex-wrap ga-1">
              <template v-for="surface in surfaces" :key="surface">
                <span
                  v-if="hasPlacement(item, surface)"
                  class="za-shot__badge"
                  :class="`za-shot__badge--${surface}`"
                >
                  {{ t(`rom.screenshots-action-${surface}`) }}
                </span>
              </template>
            </div>
            <div
              v-if="canManage"
              class="za-shot__actions d-flex flex-wrap ga-1"
            >
              <MediaManagementAction
                icon="mdi-view-dashboard-outline"
                :caption="t('rom.screenshots-action-overview')"
                :label="
                  hasPlacement(item, 'overview')
                    ? t('rom.remove-from-overview')
                    : t('rom.add-to-overview')
                "
                :selected="hasPlacement(item, 'overview')"
                :loading="mutatingId === item.id"
                @click="togglePlacement(item, 'overview')"
              />
              <MediaManagementAction
                icon="mdi-image-outline"
                tone="info"
                :caption="t('rom.screenshots-action-background')"
                :label="
                  hasPlacement(item, 'background')
                    ? t('rom.remove-as-background')
                    : t('rom.add-as-background')
                "
                :selected="hasPlacement(item, 'background')"
                :loading="mutatingId === item.id"
                @click="togglePlacement(item, 'background')"
              />
              <MediaManagementAction
                icon="mdi-delete-outline"
                tone="danger"
                :caption="t('common.delete')"
                :label="t('common.delete')"
                :loading="mutatingId === item.id"
                @click="deleteArtwork(item)"
              />
            </div>
          </MediaManagementCard>
        </li>
      </ul>
    </section>
  </div>
  <ZACarousel
    v-if="lightboxOpen"
    v-model="lightboxIndex"
    :items="artworkUrls"
    fullscreen
    show-thumbnails
    :aria-label="t('rom.artwork')"
    :title="t('rom.artwork')"
    :close-label="t('common.close')"
    @close="lightboxOpen = false"
    ><template #default="{ item, index }"
      ><img
        class="r-v2-art__carousel-image"
        :src="item"
        :alt="ownedArtwork[index]?.display_label" /></template
    ><template #thumbnail="{ item, index }"
      ><img
        class="r-v2-art__carousel-thumbnail"
        :src="item"
        :alt="ownedArtwork[index]?.display_label" /></template
  ></ZACarousel>
</template>

<style scoped>
.r-v2-art {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 20px;
  min-height: 0;
  overflow-y: auto;
  padding-right: 4px;
}
.r-v2-art__section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.r-v2-art__head,
.r-v2-art__header-actions,
.r-v2-art__row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.r-v2-art__head {
  justify-content: space-between;
}
.r-v2-art__header-actions {
  flex-wrap: wrap;
}
.r-v2-art__title {
  margin: 0;
  color: var(--r-color-fg);
  font-size: 18px;
}
.r-v2-art__subtitle,
.r-v2-art__origin,
.r-v2-art__progress {
  margin: 0;
  color: var(--r-color-fg-muted);
  font-size: 13px;
}
.r-v2-art__upload {
  min-height: 96px;
}
.r-v2-art__rows,
.r-v2-art__grid {
  display: grid;
  gap: 12px;
  margin: 0;
  padding: 0;
  list-style: none;
}
.r-v2-art__row {
  min-height: 64px;
  padding: 8px;
  border: 1px solid var(--r-color-border);
  border-radius: var(--r-radius-md);
  background: var(--r-color-bg-elevated);
}
.r-v2-art__row-preview {
  width: 56px;
  height: 48px;
  object-fit: contain;
  border-radius: var(--r-radius-sm);
  background: var(--r-color-cover-placeholder);
}
.r-v2-art__ordinal {
  margin: 0;
  color: var(--r-color-fg-muted);
  font-variant-numeric: tabular-nums;
}
.r-v2-art__row-label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.r-v2-art__grid {
  grid-template-columns: repeat(var(--za-shot-columns, 1), minmax(0, 1fr));
}
.r-v2-art__grid > li {
  min-width: 0;
}
.r-v2-art__carousel-image,
.r-v2-art__carousel-thumbnail {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}
html[data-bp~="xs"] .r-v2-art__head {
  align-items: flex-start;
  flex-direction: column;
}
html[data-bp~="xs"] .r-v2-art__row {
  flex-wrap: wrap;
}
html[data-bp~="xs"] .r-v2-art__row-label {
  min-width: calc(100% - 72px);
}
</style>
