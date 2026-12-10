<script setup lang="ts">
import { computed, ref, watch } from "vue";
import GameHeader from "@/v2/components/GameDetails/GameHeader.vue";
import GameHeroBanner from "@/v2/components/GameDetails/GameHeroBanner.vue";
import {
  useHeroStageGeometry,
  type HeroIntrinsicDimensions,
} from "@/v2/components/GameDetails/useHeroStageGeometry";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

const props = defineProps<{
  rom: DetailedRom;
  title: string;
  platformLabel: string;
  verified: boolean;
  regions: string[];
  languages: string[];
  tags: string[];
}>();
const emit = defineEmits<{
  "hero-visibility-change": [visible: boolean];
  "hero-logo-visibility-change": [visible: boolean];
}>();

const intrinsicDimensions = ref<HeroIntrinsicDimensions | null>(null);
const heroStageStyle = useHeroStageGeometry(intrinsicDimensions);
const logoFailed = ref(false);
const activeLogoUrl = computed(() => props.rom.active_owned_logo_content_url);
const usableLogoUrl = computed(() =>
  activeLogoUrl.value && !logoFailed.value ? activeLogoUrl.value : null,
);

watch(activeLogoUrl, () => {
  logoFailed.value = false;
});

watch(
  () => Boolean(heroStageStyle.value && usableLogoUrl.value),
  (visible) => emit("hero-logo-visibility-change", visible),
  { immediate: true },
);

function markLogoFailed() {
  logoFailed.value = true;
}

function updateHeroStage(dimensions: HeroIntrinsicDimensions | null) {
  intrinsicDimensions.value = dimensions;
  emit("hero-visibility-change", dimensions !== null);
}
</script>

<template>
  <div
    class="r-v2-det__game-head"
    :class="{
      'r-v2-det__game-head--with-hero': heroStageStyle,
      'r-v2-det__game-head--with-logo': usableLogoUrl,
    }"
    :style="heroStageStyle"
  >
    <GameHeroBanner :rom="rom" @hero-stage-change="updateHeroStage" />
    <div class="r-v2-det__game-head-content">
      <slot
        name="cover"
        :logo-src="heroStageStyle ? usableLogoUrl : null"
        :on-logo-error="markLogoFailed"
      />
      <GameHeader
        :rom="rom"
        :with-hero="Boolean(heroStageStyle)"
        :show-text-title="!usableLogoUrl"
        :logo-src="heroStageStyle ? null : usableLogoUrl"
        @logo-error="markLogoFailed"
        :title="title"
        :platform-label="platformLabel"
        :verified="verified"
        :regions="regions"
        :languages="languages"
        :tags="tags"
      />
    </div>
  </div>
</template>

<style scoped>
.r-v2-det__game-head {
  position: relative;
  z-index: 1;
  isolation: isolate;
  width: 100%;
  overflow: hidden;
}
.r-v2-det__game-head-content {
  width: var(--r-det-frame-w, min(100%, var(--r-page-max-w)));
  box-sizing: border-box;
  display: grid;
  grid-template-columns: var(--r-det-cover-w, var(--r-cover-w)) minmax(0, 1fr);
  align-items: end;
  column-gap: var(--r-det-column-gap, var(--r-space-12));
  min-width: 0;
  margin-inline: auto;
  padding-inline: var(--r-row-pad);
}
.r-v2-det__game-head:not(.r-v2-det__game-head--with-hero)
  .r-v2-det__game-head-content {
  padding-top: var(--r-space-6);
}
.r-v2-det__game-head:not(.r-v2-det__game-head--with-hero)
  :deep(.r-v2-det-cover) {
  padding-top: 0;
}
.r-v2-det__game-head--with-hero {
  height: var(--r-hero-stage-h);
  min-height: var(--r-hero-stage-h);
  overflow: visible;
}
.r-v2-det__game-head--with-logo {
  overflow: visible;
}
.r-v2-det__game-head--with-hero .r-v2-det__game-head-content {
  height: 100%;
  /* A bounded row keeps the header inside the Hero stage while its actions
     retain the stage-end inset. */
  grid-template-rows: minmax(0, 100%);
  align-items: end;
}
html[data-bp~="detail-two-column"]
  .r-v2-det__game-head--with-hero.r-v2-det__game-head--with-logo
  .r-v2-det__game-head-content {
  padding-top: calc(var(--r-nav-h) + var(--r-layout-detail-hero-logo-nav-gap));
}
.r-v2-det__game-head--with-hero :deep(.r-v2-det-header) {
  align-self: end;
  /* The action ribbon shares the stage baseline with the cover projection.
     Keeping its content above this inset leaves the tab row unobstructed. */
  padding-bottom: var(--r-space-7);
}
.r-v2-det__game-head--with-hero :deep(.r-v2-det-cover) {
  position: relative;
  z-index: 2;
  align-self: start;
  padding-top: 0;
  filter: drop-shadow(var(--r-elev-2));
}
.r-v2-det__game-head--with-hero :deep(.r-v2-det-cover__art) {
  outline: 1px solid color-mix(in srgb, var(--r-color-bg) 68%, transparent);
}

html[data-bp~="detail-stacked"] .r-v2-det__game-head-content {
  grid-template-columns: minmax(0, 1fr);
  justify-items: center;
  padding-top: var(--r-space-2);
  row-gap: var(--r-space-4);
}
html[data-bp~="detail-two-column"] .r-v2-det__game-head-content {
  padding-top: calc(var(--r-nav-h) + var(--r-space-6));
}
html[data-bp~="detail-two-column"]
  .r-v2-det__game-head--with-hero
  .r-v2-det__game-head-content {
  max-width: 100%;
}
html[data-bp~="detail-stacked"] .r-v2-det__game-head--with-hero {
  height: auto;
  min-height: 0;
  overflow: clip;
}
html[data-bp~="detail-stacked"]
  .r-v2-det__game-head--with-hero
  :deep(.r-v2-hero) {
  position: relative;
  height: var(--r-hero-stage-h);
}
html[data-bp~="detail-stacked"]
  .r-v2-det__game-head--with-hero
  .r-v2-det__game-head-content {
  height: auto;
}
/* The stacked logo stays in normal flow with its cover, but overlaps the
   Hero's lower fade so the artwork and column read as one compact header. */
html[data-bp~="detail-stacked"]
  .r-v2-det__game-head--with-hero.r-v2-det__game-head--with-logo
  .r-v2-det__game-head-content {
  margin-top: calc(
    -1 * (var(--r-space-10) + var(--r-layout-detail-hero-logo-nav-gap))
  );
}
html[data-bp~="detail-stacked"]
  .r-v2-det__game-head--with-hero
  :deep(.r-v2-det-cover) {
  filter: none;
}
</style>
