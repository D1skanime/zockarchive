<script setup lang="ts">
import { ZACarousel, ZADropzone, ZAEmptyState } from "@v2/lib";
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import type { RomOwnedMediaSchema } from "@/__generated__";
import MediaManagementAction from "@/v2/components/GameDetails/MediaManagementAction.vue";
import MediaManagementCard from "@/v2/components/GameDetails/MediaManagementCard.vue";
import MediaUploadControl from "@/v2/components/GameDetails/MediaUploadControl.vue";
import { useLogoMedia } from "@/v2/components/GameDetails/useLogoMedia";
import { useOwnedMediaMutation } from "@/v2/components/GameDetails/useOwnedMediaMutation";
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
const uploadDropzone = ref<InstanceType<typeof ZADropzone> | null>(null);
const lightboxIndex = ref(0);
const lightboxOpen = ref(false);
const gallery = ref<HTMLElement | null>(null);
const { wide1, wide2 } = useBreakpoint();
const { columns } = useResponsiveColumns(gallery, {
  cardWidth: 200,
  gap: 12,
  maxColumns: () => (wide1.value ? (wide2.value ? 5 : 4) : Infinity),
});

async function refreshCanonical() {
  await romsStore.refreshRom(props.rom.id);
}

const mutation = useOwnedMediaMutation({
  rom: () => props.rom,
  refreshCanonical,
});
const { mutatingId, uploading, uploadProgress } = mutation;
const {
  activeLogoId,
  ownedLogos,
  uploadLogos,
  selectLogo,
  clearLogo,
  deleteLogo,
} = useLogoMedia({ rom: () => props.rom, mutation });
const logoUrls = computed(() =>
  ownedLogos.value.map((item) => mediaContentUrl(item.id)),
);

function mediaContentUrl(mediaId: number) {
  return `/api/roms/${props.rom.id}/media/${mediaId}/content`;
}
function mediaProvenance(item: RomOwnedMediaSchema) {
  if (item.origin === "upload") return t("rom.owned-media-provenance-upload");
  if (item.provider)
    return t("rom.owned-media-provenance-provider", {
      provider: item.provider,
    });
  return t("rom.owned-media-provenance-unavailable");
}
</script>

<template>
  <div class="r-v2-logo">
    <section class="r-v2-logo__section" aria-labelledby="logo-heading">
      <header class="r-v2-logo__head">
        <div>
          <h3 id="logo-heading" class="r-v2-logo__title">
            {{ t("rom.logos") }}
          </h3>
          <p class="r-v2-logo__subtitle">{{ t("rom.logo-hint") }}</p>
        </div>
        <div v-if="canManage" class="r-v2-logo__header-actions">
          <MediaManagementAction
            v-if="activeLogoId !== null"
            icon="mdi-format-title"
            :caption="t('rom.clear-active-logo')"
            :label="t('rom.clear-active-logo')"
            :loading="mutatingId === activeLogoId"
            @click="clearLogo"
          />
          <MediaUploadControl
            :available="canManage"
            :loading="uploading"
            :disabled="uploading"
            :label="t('rom.upload-logo')"
            :hint="t('rom.owned-media-image-hint')"
            @upload="uploadDropzone?.open()"
          />
        </div>
      </header>
      <ZADropzone
        ref="uploadDropzone"
        class="r-v2-logo__upload"
        :title="t('rom.upload-logo')"
        :hint="t('rom.owned-media-image-hint')"
        :input-label="t('rom.upload-logo')"
        accept="image/png,image/jpeg,image/webp,image/gif"
        multiple
        :disabled="uploading || !canManage"
        @files="uploadLogos"
      />
      <p
        v-for="(progress, name) in uploadProgress"
        :key="name"
        class="r-v2-logo__progress"
      >
        {{ name }} {{ progress }}%
      </p>
      <ZAEmptyState
        v-if="ownedLogos.length === 0"
        icon="mdi-format-title"
        :title="t('rom.logos-empty')"
      />
      <ul
        v-else
        ref="gallery"
        class="r-v2-logo__grid"
        :style="{ '--za-shot-columns': columns }"
      >
        <li v-for="(item, index) in ownedLogos" :key="item.id">
          <MediaManagementCard
            :url="mediaContentUrl(item.id)"
            :label="t('rom.logo-open', { name: item.display_label })"
            preview-fit="contain"
            @preview="
              lightboxIndex = index;
              lightboxOpen = true;
            "
          >
            <span class="za-shot__source">{{ item.display_label }}</span>
            <span class="za-shot__source">{{ mediaProvenance(item) }}</span>
            <div
              v-if="canManage"
              class="za-shot__actions d-flex flex-wrap ga-1"
            >
              <MediaManagementAction
                icon="mdi-format-title"
                :caption="
                  activeLogoId === item.id
                    ? t('rom.active-logo')
                    : t('rom.title-logo')
                "
                :label="
                  activeLogoId === item.id
                    ? t('rom.active-logo')
                    : t('rom.select-active-logo')
                "
                :selected="activeLogoId === item.id"
                :loading="mutatingId === item.id"
                @click="selectLogo(item)"
              />
              <MediaManagementAction
                icon="mdi-delete-outline"
                tone="danger"
                :caption="t('common.delete')"
                :label="t('common.delete')"
                :loading="mutatingId === item.id"
                @click="deleteLogo(item)"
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
    :items="logoUrls"
    fullscreen
    show-thumbnails
    :aria-label="t('rom.logos')"
    :title="t('rom.logos')"
    :close-label="t('common.close')"
    @close="lightboxOpen = false"
  >
    <template #default="{ item, index }">
      <img
        class="r-v2-logo__carousel-image"
        :src="item"
        :alt="ownedLogos[index]?.display_label"
      />
    </template>
    <template #thumbnail="{ item, index }">
      <img
        class="r-v2-logo__carousel-thumbnail"
        :src="item"
        :alt="ownedLogos[index]?.display_label"
      />
    </template>
  </ZACarousel>
</template>

<style scoped>
.r-v2-logo {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--r-space-5);
  min-height: 0;
  overflow-y: auto;
  padding-right: var(--r-space-1);
}
.r-v2-logo__section {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-3);
}
.r-v2-logo__head,
.r-v2-logo__header-actions {
  display: flex;
  align-items: center;
  gap: var(--r-space-2);
}
.r-v2-logo__head {
  justify-content: space-between;
}
.r-v2-logo__header-actions {
  flex-wrap: wrap;
}
.r-v2-logo__title {
  margin: 0;
  color: var(--r-color-fg);
  font-size: var(--r-font-size-lg);
}
.r-v2-logo__subtitle,
.r-v2-logo__progress {
  margin: 0;
  color: var(--r-color-fg-muted);
  font-size: var(--r-font-size-sm);
}
.r-v2-logo__upload {
  min-height: 96px;
}
.r-v2-logo__grid {
  display: grid;
  grid-template-columns: repeat(var(--za-shot-columns, 1), minmax(0, 1fr));
  gap: var(--r-space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}
.r-v2-logo__grid > li {
  min-width: 0;
}
.r-v2-logo__carousel-image,
.r-v2-logo__carousel-thumbnail {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}
html[data-bp~="xs"] .r-v2-logo__head {
  align-items: flex-start;
  flex-direction: column;
}
</style>
