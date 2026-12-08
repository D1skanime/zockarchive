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
