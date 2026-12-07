<script setup lang="ts">
import { ZACarousel, ZADropzone, ZAEmptyState } from "@v2/lib";
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import MediaManagementAction from "@/v2/components/GameDetails/MediaManagementAction.vue";
import MediaManagementCard from "@/v2/components/GameDetails/MediaManagementCard.vue";
import MediaUploadControl from "@/v2/components/GameDetails/MediaUploadControl.vue";
import { useHeroMedia } from "@/v2/components/GameDetails/useHeroMedia";
import { useOwnedMediaMutation } from "@/v2/components/GameDetails/useOwnedMediaMutation";
import { useCan } from "@/v2/composables/useCan";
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
const mutation = useOwnedMediaMutation({
  rom: () => props.rom,
  refreshCanonical: () => store.refreshRom(props.rom.id),
});
const {
  activeHeroId,
  clearHero,
  heroUrls,
  ownedHeroes,
  provenance,
  selectHero,
} = useHeroMedia({ rom: () => props.rom, mutation });
</script>

<template>
  <div class="r-v2-heroes">
    <header class="r-v2-heroes__head">
      <div>
        <h3>{{ t("rom.heroes") }}</h3>
        <p>{{ t("rom.owned-media-hint") }}</p>
      </div>
      <div v-if="canManage" class="d-flex flex-wrap ga-2">
        <MediaManagementAction
          v-if="activeHeroId !== null"
          icon="mdi-panorama-variant-outline"
          :caption="t('rom.heroes')"
          :label="t('rom.heroes')"
          :loading="mutation.mutatingId === activeHeroId"
          @click="clearHero"
        />
        <MediaUploadControl
          :available="canManage"
          :loading="mutation.uploading"
          :disabled="mutation.uploading"
          :label="t('rom.heroes')"
          :hint="t('rom.owned-media-image-hint')"
          @upload="dropzone?.open()"
        />
      </div>
    </header>
    <ZADropzone
      ref="dropzone"
      :title="t('rom.heroes')"
      :hint="t('rom.owned-media-image-hint')"
      :input-label="t('rom.heroes')"
      accept="image/*,video/webm"
      multiple
      :disabled="mutation.uploading || !canManage"
      @files="(files) => mutation.uploadMedia('hero', files)"
    />
    <ZAEmptyState
      v-if="ownedHeroes.length === 0"
      icon="mdi-panorama-variant-outline"
      :title="t('rom.heroes-empty')"
    />
    <ul v-else class="r-v2-heroes__grid">
      <li v-for="(item, index) in ownedHeroes" :key="item.id">
        <MediaManagementCard
          :url="heroUrls[index]"
          :label="item.display_label"
          @preview="
            previewIndex = index;
            previewOpen = true;
          "
        >
          <span class="za-shot__source">{{ item.display_label }}</span
          ><span class="za-shot__source">{{ provenance(item) }}</span>
          <div v-if="canManage" class="za-shot__actions d-flex flex-wrap ga-1">
            <MediaManagementAction
              icon="mdi-panorama-variant-outline"
              :caption="t('rom.heroes')"
              :label="t('rom.heroes')"
              :selected="activeHeroId === item.id"
              :loading="mutation.mutatingId === item.id"
              @click="selectHero(item)"
            />
            <MediaManagementAction
              icon="mdi-delete-outline"
              tone="danger"
              :caption="t('common.delete')"
              :label="t('common.delete')"
              :loading="mutation.mutatingId === item.id"
              @click="mutation.deleteMedia(item, t('rom.heroes'))"
            />
          </div>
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
      ><img :src="item" :alt="ownedHeroes[index]?.display_label" /></template
    ><template #thumbnail="{ item, index }"
      ><img :src="item" :alt="ownedHeroes[index]?.display_label" /></template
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
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: var(--r-space-3);
  list-style: none;
  padding: 0;
}
html[data-bp~="xs"] .r-v2-heroes__head {
  align-items: flex-start;
  flex-direction: column;
}
</style>
