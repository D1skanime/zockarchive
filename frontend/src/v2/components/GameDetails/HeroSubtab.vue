<script setup lang="ts">
import { ZACarousel, ZADropzone, ZAEmptyState } from "@v2/lib";
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import HeroFocusPreview from "@/v2/components/GameDetails/HeroFocusPreview.vue";
import MediaManagementAction from "@/v2/components/GameDetails/MediaManagementAction.vue";
import MediaManagementCard from "@/v2/components/GameDetails/MediaManagementCard.vue";
import MediaUploadControl from "@/v2/components/GameDetails/MediaUploadControl.vue";
import { useHeroMedia } from "@/v2/components/GameDetails/useHeroMedia";
import { useOwnedMediaMutation } from "@/v2/components/GameDetails/useOwnedMediaMutation";
import { useBreakpoint } from "@/v2/composables/useBreakpoint";
import { useCan } from "@/v2/composables/useCan";
import { useResponsiveColumns } from "@/v2/composables/useResponsiveColumns";
import storeRoms, {
  type DetailedRom,
} from "@/v2/data/adapters/legacy/stores/roms";

const props = defineProps<{ rom: DetailedRom }>();
const { t } = useI18n();
const canManage = useCan("rom.edit", { kind: "rom", id: props.rom.id });
const store = storeRoms();
const dropzone = ref<InstanceType<typeof ZADropzone> | null>(null);
const previewIndex = ref(0);
const previewOpen = ref(false);
const editingFocusId = ref<number | null>(null);
const gallery = ref<HTMLElement | null>(null);
const { wide1, wide2 } = useBreakpoint();
const { columns } = useResponsiveColumns(gallery, {
  cardWidth: 300,
  gap: 12,
  maxColumns: () => (wide1.value ? (wide2.value ? 4 : 3) : Infinity),
});
const mutation = useOwnedMediaMutation({
  rom: () => props.rom,
  refreshCanonical: async () => {
    await store.refreshRom(props.rom.id);
  },
});
const {
  activeHeroId,
  clearHero,
  heroUrls,
  ownedHeroes,
  provenance,
  resetFocus,
  saveFocus,
  selectHero,
} = useHeroMedia({ rom: () => props.rom, mutation });

const isActiveHero = (mediaId: number) => activeHeroId.value === mediaId;
const isMutating = (mediaId: number | null) =>
  mutation.mutatingId.value === mediaId;
const isEditingFocus = (mediaId: number) => editingFocusId.value === mediaId;
</script>

<template>
  <div class="r-v2-heroes">
    <header class="r-v2-heroes__head">
      <div>
        <h3>{{ t("rom.heroes") }}</h3>
        <p>{{ t("rom.heroes-hint") }}</p>
      </div>
      <div v-if="canManage" class="d-flex flex-wrap ga-2">
        <MediaManagementAction
          v-if="activeHeroId !== null"
          icon="mdi-panorama-variant-outline"
          :caption="t('rom.remove-active-hero')"
          :label="t('rom.remove-active-hero')"
          :loading="isMutating(activeHeroId)"
          @click="clearHero"
        />
        <MediaUploadControl
          :available="canManage"
          :loading="mutation.uploading.value"
          :disabled="mutation.uploading.value"
          :label="t('rom.upload-hero')"
          :hint="t('rom.owned-media-image-hint')"
          @upload="dropzone?.open()"
        />
      </div>
    </header>
    <ZADropzone
      ref="dropzone"
      :title="t('rom.upload-hero')"
      :hint="t('rom.owned-media-image-hint')"
      :input-label="t('rom.heroes')"
      accept="image/*,video/webm"
      multiple
      :disabled="mutation.uploading.value || !canManage"
      @files="(files) => mutation.uploadMedia('hero', files)"
    />
    <ZAEmptyState
      v-if="ownedHeroes.length === 0"
      icon="mdi-panorama-variant-outline"
      :title="t('rom.heroes-empty')"
    />
    <ul
      v-else
      ref="gallery"
      class="r-v2-heroes__grid"
      :style="{ '--za-shot-columns': columns }"
    >
      <li v-for="(item, index) in ownedHeroes" :key="item.id">
        <MediaManagementCard
          :url="heroUrls[index]"
          :label="item.display_label"
          :mime-type="item.mime_type"
          preview-fit="contain"
          @preview="
            previewIndex = index;
            previewOpen = true;
          "
        >
          <span
            v-if="
              item.mime_type === 'image/webp' || item.mime_type === 'video/webm'
            "
            class="za-shot__source"
            >{{ t("rom.animated-preview") }}</span
          >
          <span class="za-shot__source">{{ item.display_label }}</span
          ><span class="za-shot__source">{{ provenance(item) }}</span>
          <div v-if="canManage" class="za-shot__actions d-flex flex-wrap ga-1">
            <MediaManagementAction
              icon="mdi-crosshairs-gps"
              :caption="t('rom.hero-focus-edit')"
              :label="t('rom.hero-focus-edit')"
              :pressed="isEditingFocus(item.id)"
              :disabled="isMutating(item.id)"
              @click="editingFocusId = isEditingFocus(item.id) ? null : item.id"
            />
            <MediaManagementAction
              icon="mdi-panorama-variant-outline"
              :caption="t('rom.use-as-hero')"
              :label="t('rom.use-as-hero')"
              :selected="isActiveHero(item.id)"
              :loading="isMutating(item.id)"
              @click="selectHero(item)"
            />
            <MediaManagementAction
              icon="mdi-delete-outline"
              tone="danger"
              :caption="t('common.delete')"
              :label="t('common.delete')"
              :loading="isMutating(item.id)"
              @click="mutation.deleteMedia(item, t('rom.heroes'))"
            />
          </div>
          <HeroFocusPreview
            v-if="isEditingFocus(item.id)"
            :medium="item"
            :url="heroUrls[index]"
            :can-manage="canManage"
            :saving="isMutating(item.id)"
            @save="saveFocus"
            @reset="resetFocus"
            @close="editingFocusId = null"
          />
        </MediaManagementCard>
      </li>
    </ul>
  </div>
  <ZACarousel
    v-if="previewOpen"
    v-model="previewIndex"
    :items="heroUrls"
    fullscreen
    show-thumbnails
    :aria-label="t('rom.heroes')"
    :title="t('rom.heroes')"
    :close-label="t('common.close')"
    @close="previewOpen = false"
    ><template #default="{ item, index }"
      ><video
        v-if="ownedHeroes[index]?.mime_type === 'video/webm'"
        class="r-v2-heroes__carousel-image"
        :src="item"
        muted
        loop
        autoplay
        playsinline
        :aria-label="ownedHeroes[index]?.display_label" /><img
        class="r-v2-heroes__carousel-image"
        v-else
        :src="item"
        :alt="ownedHeroes[index]?.display_label" /></template
    ><template #thumbnail="{ item, index }"
      ><img
        class="r-v2-heroes__carousel-image"
        :src="item"
        :alt="ownedHeroes[index]?.display_label" /></template
  ></ZACarousel>
</template>

<style scoped>
.r-v2-heroes {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: var(--r-space-3);
  min-height: 0;
  overflow-y: auto;
}
.r-v2-heroes__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--r-space-2);
}
.r-v2-heroes__head h3,
.r-v2-heroes__head p {
  margin: 0;
}
.r-v2-heroes__head p {
  color: var(--r-color-fg-muted);
}
.r-v2-heroes__grid {
  display: grid;
  grid-template-columns: repeat(var(--za-shot-columns, 1), minmax(0, 1fr));
  gap: var(--r-space-3);
  list-style: none;
  padding: 0;
}
.r-v2-heroes__grid > li {
  min-width: 0;
}
.r-v2-heroes__carousel-image {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}
html[data-bp~="xs"] .r-v2-heroes__head {
  align-items: flex-start;
  flex-direction: column;
}
</style>
