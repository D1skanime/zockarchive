<script setup lang="ts">
import { ref } from "vue";
import GameHeader from "@/v2/components/GameDetails/GameHeader.vue";
import GameHeroBanner from "@/v2/components/GameDetails/GameHeroBanner.vue";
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

const heroVisible = ref(false);
function updateHeroVisibility(visible: boolean) {
  heroVisible.value = visible;
  emit("hero-visibility-change", visible);
}
</script>

<template>
  <div
    class="r-v2-det__game-head"
    :class="{ 'r-v2-det__game-head--with-hero': heroVisible }"
  >
    <GameHeroBanner :rom="rom" @availability-change="updateHeroVisibility" />
    <div class="r-v2-det__game-head-content">
      <slot name="cover" />
      <GameHeader
        :rom="rom"
        :title="title"
        :platform-label="platformLabel"
        :verified="verified"
        :regions="regions"
        :languages="languages"
        :tags="tags"
        :has-hero="heroVisible"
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
  column-gap: 52px;
  min-width: 0;
  margin-inline: auto;
  padding-inline: var(--r-row-pad);
}
.r-v2-det__game-head--with-hero {
  height: 300px;
  min-height: 300px;
  overflow: visible;
}
.r-v2-det__game-head--with-hero .r-v2-det__game-head-content {
  height: 100%;
  grid-template-columns: 180px minmax(0, 1fr);
  align-items: center;
  column-gap: 36px;
}
.r-v2-det__game-head--with-hero :deep(.r-v2-det-cover) {
  width: 180px;
  align-self: end;
  padding-top: 0;
  position: relative;
  z-index: 2;
  transform: translateY(28px);
  filter: drop-shadow(0 10px 18px color-mix(in srgb, black 42%, transparent));
}
.r-v2-det__game-head--with-hero :deep(.r-v2-det-cover__art) {
  outline: 1px solid color-mix(in srgb, var(--r-color-bg) 68%, transparent);
}

html[data-bp~="sm-and-down"] .r-v2-det__game-head-content {
  grid-template-columns: minmax(0, 1fr);
  justify-items: center;
  padding-top: 8px;
  row-gap: 14px;
}
html[data-bp~="sm-and-down"] .r-v2-det__game-head--with-hero {
  height: auto;
  min-height: 0;
  overflow: visible;
}
/* Mobile stacks the cover above the functional header. Keep only the Hero
   artwork at the compact height; clipping the stage itself would hide the
   logo, navigation, and action controls below the cover. */
html[data-bp~="sm-and-down"]
  .r-v2-det__game-head--with-hero
  .r-v2-det__game-head-content {
  height: auto;
}
html[data-bp~="sm-and-down"] .r-v2-det__game-head--with-hero :deep(.r-v2-hero) {
  height: 300px;
  bottom: auto;
}
html[data-bp~="sm-and-down"]
  .r-v2-det__game-head--with-hero
  :deep(.r-v2-det-cover) {
  transform: none;
  filter: none;
}
</style>
