<script setup lang="ts">
import { ref } from "vue";
import GameHeader from "@/v2/components/GameDetails/GameHeader.vue";
import GameHeroBanner from "@/v2/components/GameDetails/GameHeroBanner.vue";
import {
  useHeroStageGeometry,
  type HeroIntrinsicDimensions,
} from "@/v2/components/GameDetails/useHeroStageGeometry";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

defineProps<{
  rom: DetailedRom;
  title: string;
  platformLabel: string;
  verified: boolean;
  regions: string[];
  languages: string[];
  tags: string[];
}>();
const emit = defineEmits<{ "hero-visibility-change": [visible: boolean] }>();

const intrinsicDimensions = ref<HeroIntrinsicDimensions | null>(null);
const heroStageStyle = useHeroStageGeometry(intrinsicDimensions);

function updateHeroStage(dimensions: HeroIntrinsicDimensions | null) {
  intrinsicDimensions.value = dimensions;
  emit("hero-visibility-change", dimensions !== null);
}
</script>

<template>
  <div
    class="r-v2-det__game-head"
    :class="{ 'r-v2-det__game-head--with-hero': heroStageStyle }"
    :style="heroStageStyle"
  >
    <GameHeroBanner :rom="rom" @hero-stage-change="updateHeroStage" />
    <div class="r-v2-det__game-head-content">
      <slot name="cover" />
      <GameHeader
        :rom="rom"
        :with-hero="Boolean(heroStageStyle)"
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
  width: min(100%, var(--r-page-max-w));
  display: grid;
  grid-template-columns: var(--r-cover-w) minmax(0, 1fr);
  align-items: end;
  column-gap: var(--r-space-12);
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
.r-v2-det__game-head--with-hero .r-v2-det__game-head-content {
  height: 100%;
  /* The cover is deliberately projected below the stage. Keep its intrinsic
     1.5x height from turning the shared grid row into a taller layout box. */
  grid-template-rows: minmax(0, 100%);
  align-items: end;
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
  align-self: end;
  padding-top: 0;
  transform: translateY(
    calc((var(--r-cover-w) * 1.5) - var(--r-hero-stage-cover-projection))
  );
  filter: drop-shadow(var(--r-elev-2));
}
.r-v2-det__game-head--with-hero :deep(.r-v2-det-cover__art) {
  outline: 1px solid color-mix(in srgb, var(--r-color-bg) 68%, transparent);
}

html[data-bp~="sm-and-down"] .r-v2-det__game-head-content {
  grid-template-columns: minmax(0, 1fr);
  justify-items: center;
  padding-top: var(--r-space-2);
  row-gap: var(--r-space-4);
}
html[data-bp~="sm-and-down"] .r-v2-det__game-head--with-hero {
  height: auto;
  min-height: 0;
  overflow: clip;
}
html[data-bp~="sm-and-down"] .r-v2-det__game-head--with-hero :deep(.r-v2-hero) {
  position: relative;
  height: var(--r-hero-stage-h);
}
html[data-bp~="sm-and-down"]
  .r-v2-det__game-head--with-hero
  .r-v2-det__game-head-content {
  height: auto;
}
html[data-bp~="sm-and-down"]
  .r-v2-det__game-head--with-hero
  :deep(.r-v2-det-cover) {
  transform: none;
  filter: none;
}
</style>
