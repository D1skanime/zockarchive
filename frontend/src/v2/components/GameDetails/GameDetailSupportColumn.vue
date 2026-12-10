<script setup lang="ts">
import type { RomHLTBMetadata } from "@/__generated__";
import GameMetricsSections from "@/v2/components/GameActions/GameMetricsSections.vue";
import HLTBStrip from "@/v2/components/GameDetails/HLTBStrip.vue";
import SimilarGamesSection from "@/v2/components/GameDetails/SimilarGamesSection.vue";
import type { SimilarGameLibraryEntry } from "@/v2/composables/useSimilarGameLibraryResolution";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

defineProps<{
  rom: DetailedRom;
  hltb: RomHLTBMetadata | null | undefined;
  similarGames: SimilarGameLibraryEntry[];
}>();
</script>

<template>
  <aside class="r-v2-det-support">
    <GameMetricsSections v-if="rom.rom_user" :rom="rom" />
    <HLTBStrip :metadata="hltb" />
    <SimilarGamesSection :items="similarGames" />
  </aside>
</template>

<style scoped>
.r-v2-det-support {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-5);
  min-width: 0;
  margin-top: calc(
    var(--r-det-support-cover-clearance, 0px) + var(--r-space-3)
  );
}
.r-v2-det-support :deep(.r-v2-det-hltb) {
  max-width: 100%;
  flex-wrap: wrap;
}
.r-v2-det-support :deep(.overview-tab__section) {
  margin: 0;
}
.r-v2-det-support :deep(.game-metrics),
.r-v2-det-support :deep(.r-v2-metric-menu) {
  min-width: 0;
  max-width: 100%;
}
.r-v2-det-support :deep(.r-v2-metric-menu__rating) {
  max-width: 100%;
}
html[data-bp~="detail-two-column"][data-bp~="md-and-down"]
  .r-v2-det-support
  :deep(.r-v2-metric-menu) {
  padding-inline: 0;
}
html[data-bp~="detail-two-column"][data-bp~="md-and-down"]
  .r-v2-det-support
  :deep(.r-v2-metric-menu__rating) {
  /* Ten compact 18px ratings plus 2px hit padding fit the fixed 220px rail. */
  max-width: 220px;
}
html[data-bp~="detail-two-column"][data-bp~="md-and-down"]
  .r-v2-det-support
  :deep(.r-v2-metric-menu__rating .r-rating__item) {
  padding: 2px;
}
html[data-bp~="detail-two-column"][data-bp~="md-and-down"]
  .r-v2-det-support
  :deep(.r-v2-metric-menu__header) {
  padding-inline: 0;
}
html[data-bp~="sm-and-down"] .r-v2-det-support {
  margin-top: 0;
  padding: var(--r-space-4) var(--r-row-pad) 0;
}
html[data-bp~="sm-and-down"] .r-v2-det-support :deep(.game-metrics) {
  display: none;
}
</style>
