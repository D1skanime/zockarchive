<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useReducedMotion } from "@/v2/composables/useReducedMotion";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

const props = defineProps<{ rom: DetailedRom }>();
const failed = ref(false);
const { enabled: reducedMotion } = useReducedMotion();
const hero = computed(() =>
  (props.rom.owned_media ?? []).find(
    (item) =>
      item.id === props.rom.active_owned_hero_media_id &&
      item.role === "hero" &&
      item.state === "active" &&
      item.owned_path,
  ),
);
const source = computed(() => props.rom.active_owned_hero_content_url ?? null);
const isVideo = computed(() => hero.value?.mime_type === "video/webm");

watch(source, () => {
  failed.value = false;
});
</script>

<template>
  <section v-if="source && !failed" class="r-v2-hero" aria-label="Game hero">
    <video
      v-if="isVideo"
      class="r-v2-hero__media"
      :src="source"
      muted
      loop
      playsinline
      :autoplay="!reducedMotion"
      :aria-hidden="true"
      @error="failed = true"
    />
    <img
      v-else
      class="r-v2-hero__media"
      :src="source"
      :alt="hero?.display_label ?? ''"
      @error="failed = true"
    />
  </section>
</template>

<style scoped>
.r-v2-hero {
  position: relative;
  overflow: hidden;
  min-height: clamp(9rem, 22vw, 20rem);
  border-radius: var(--r-radius-lg);
  background: var(--r-color-surface);
}
.r-v2-hero::after {
  position: absolute;
  inset: auto 0 0;
  height: 35%;
  background: linear-gradient(transparent, var(--r-color-bg));
  content: "";
  pointer-events: none;
}
.r-v2-hero__media {
  display: block;
  width: 100%;
  height: 100%;
  min-height: inherit;
  object-fit: cover;
  object-position: center;
}
@media (prefers-reduced-motion: reduce) {
  .r-v2-hero__media {
    animation: none;
  }
}
</style>
