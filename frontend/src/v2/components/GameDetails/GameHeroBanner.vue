<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useReducedMotion } from "@/v2/composables/useReducedMotion";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

const props = defineProps<{ rom: DetailedRom }>();
const emit = defineEmits<{ "availability-change": [available: boolean] }>();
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
  emit("availability-change", false);
});

function markAvailable() {
  emit("availability-change", true);
}

function markUnavailable() {
  failed.value = true;
  emit("availability-change", false);
}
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
      @loadeddata="markAvailable"
      @error="markUnavailable"
    />
    <img
      v-else
      class="r-v2-hero__media"
      :src="source"
      :alt="hero?.display_label ?? ''"
      @load="markAvailable"
      @error="markUnavailable"
    />
  </section>
</template>

<style scoped>
.r-v2-hero {
  position: absolute;
  z-index: -1;
  inset: 0;
  overflow: hidden;
  background: transparent;
}
.r-v2-hero__media {
  display: block;
  width: 100%;
  height: 100%;
  min-height: 100%;
  /* The source alpha, rather than a colored overlay, reveals the selected page
     background around the shared head. */
  -webkit-mask-image:
    linear-gradient(to right, transparent, black 12%, black 88%, transparent),
    linear-gradient(
      to bottom,
      transparent,
      black 12%,
      black 48%,
      rgb(0 0 0 / 72%) 66%,
      rgb(0 0 0 / 26%) 86%,
      transparent
    );
  -webkit-mask-composite: source-in;
  mask-image:
    linear-gradient(to right, transparent, black 12%, black 88%, transparent),
    linear-gradient(
      to bottom,
      transparent,
      black 12%,
      black 48%,
      rgb(0 0 0 / 72%) 66%,
      rgb(0 0 0 / 26%) 86%,
      transparent
    );
  mask-composite: intersect;
  object-fit: cover;
  object-position: center;
}
html[data-bp~="sm-and-down"] .r-v2-hero__media {
  object-position: center top;
}
@media (prefers-reduced-motion: reduce) {
  .r-v2-hero__media {
    animation: none;
  }
}
</style>
