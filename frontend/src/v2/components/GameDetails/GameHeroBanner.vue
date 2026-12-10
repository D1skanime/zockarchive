<script setup lang="ts">
import { computed, ref, watch } from "vue";
import type { HeroIntrinsicDimensions } from "@/v2/components/GameDetails/useHeroStageGeometry";
import { useReducedMotion } from "@/v2/composables/useReducedMotion";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

const props = defineProps<{ rom: DetailedRom }>();
const emit = defineEmits<{
  "hero-stage-change": [dimensions: HeroIntrinsicDimensions | null];
}>();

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
const focusPosition = computed(() => {
  const focusX = hero.value?.focus_x;
  const focusY = hero.value?.focus_y;
  if (focusX == null || focusY == null) return "50% 30%";

  const x = Math.min(100, Math.max(0, focusX));
  const y = Math.min(100, Math.max(0, focusY));
  return `${x}% ${y}%`;
});

watch(source, () => {
  failed.value = false;
  emit("hero-stage-change", null);
});

function markAvailable(width: number, height: number) {
  if (width <= 0 || height <= 0) {
    markUnavailable();
    return;
  }
  emit("hero-stage-change", { width, height });
}

function onImageLoad(event: Event) {
  const image = event.currentTarget as HTMLImageElement;
  markAvailable(image.naturalWidth, image.naturalHeight);
}

function onVideoMetadata(event: Event) {
  const video = event.currentTarget as HTMLVideoElement;
  markAvailable(video.videoWidth, video.videoHeight);
}

function markUnavailable() {
  failed.value = true;
  emit("hero-stage-change", null);
}
</script>

<template>
  <section v-if="source && !failed" class="r-v2-hero" aria-label="Game hero">
    <div class="r-v2-hero__backdrop" aria-hidden="true">
      <video
        v-if="isVideo"
        class="r-v2-hero__backdrop-media"
        :src="source"
        muted
        loop
        playsinline
        :autoplay="!reducedMotion"
        :style="{ objectPosition: focusPosition }"
      />
      <img
        v-else
        class="r-v2-hero__backdrop-media"
        :src="source"
        alt=""
        :style="{ objectPosition: focusPosition }"
      />
    </div>
    <div class="r-v2-hero__stage">
      <div class="r-v2-hero__media-frame">
        <video
          v-if="isVideo"
          class="r-v2-hero__media"
          :src="source"
          muted
          loop
          playsinline
          :autoplay="!reducedMotion"
          :aria-hidden="true"
          :style="{ objectPosition: focusPosition }"
          @loadedmetadata="onVideoMetadata"
          @error="markUnavailable"
        />
        <img
          v-else
          class="r-v2-hero__media"
          :src="source"
          :alt="hero?.display_label ?? ''"
          :style="{ objectPosition: focusPosition }"
          @load="onImageLoad"
          @error="markUnavailable"
        />
      </div>
    </div>
  </section>
</template>

<style scoped>
.r-v2-hero {
  position: absolute;
  z-index: -1;
  inset: 0;
  display: grid;
  place-items: start center;
  width: 100%;
  max-width: 100%;
  overflow: hidden;
}
.r-v2-hero__backdrop {
  position: absolute;
  inset: 0;
  overflow: hidden;
  opacity: var(--r-hero-stage-backdrop-opacity);
  -webkit-mask-image: linear-gradient(
    to bottom,
    black var(--r-hero-stage-lower-fade-start),
    transparent
  );
  mask-image: linear-gradient(
    to bottom,
    black var(--r-hero-stage-lower-fade-start),
    transparent
  );
}
.r-v2-hero__backdrop-media {
  width: 100%;
  height: 100%;
  filter: blur(var(--r-space-10));
  object-fit: cover;
  transform: scale(1.04);
}
.r-v2-hero__stage {
  position: relative;
  z-index: 1;
  display: grid;
  place-items: start center;
  width: min(100%, var(--r-hero-stage-w));
  max-width: 100%;
  height: var(--r-hero-stage-h);
}
.r-v2-hero__media-frame {
  width: min(100%, var(--r-hero-stage-w));
  max-width: 100%;
  height: 100%;
  -webkit-mask-image:
    linear-gradient(
      to bottom,
      black var(--r-hero-stage-lower-fade-start),
      transparent
    ),
    linear-gradient(to right, transparent, black 12%, black 88%, transparent);
  -webkit-mask-composite: source-in;
  mask-image:
    linear-gradient(
      to bottom,
      black var(--r-hero-stage-lower-fade-start),
      transparent
    ),
    linear-gradient(to right, transparent, black 12%, black 88%, transparent);
  mask-composite: intersect;
}
/* The broad qualified stage is a composition frame. Its media frame retains
   intrinsic width, so the side fade remains aligned with visible artwork. */
html[data-bp~="wide-1"][data-bp~="tall"] .r-v2-hero__stage {
  width: var(--r-det-frame-w, var(--r-hero-stage-w));
}
.r-v2-hero__media {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}
html[data-bp~="sm-and-down"] .r-v2-hero__media {
  object-fit: cover;
}
@media (prefers-reduced-motion: reduce) {
  .r-v2-hero__backdrop-media {
    transform: none;
  }
}
</style>
