<script setup lang="ts">
// BackgroundArt owns the selected-cover cross-fade and the ZA glass fallback.
// Views paint a cover
// URL via the injected `r-v2-set-background-art` provider; we swap between
// layer A and layer B so there's always a smooth transition, never a flash.
import { computed } from "vue";

defineOptions({ inheritAttrs: false });

const props = withDefaults(
  defineProps<{
    layerA: string | null;
    layerB: string | null;
    activeLayer: "a" | "b";
    suppressFallback?: boolean;
    start?: number | null;
  }>(),
  { suppressFallback: false, start: null },
);

const boundaryStyle = computed(() =>
  props.start === null
    ? undefined
    : { "--r-v2-background-art-start": `${props.start}px` },
);
</script>

<template>
  <div
    class="r-v2-bg"
    :class="{ 'r-v2-bg--bounded': start !== null }"
    :style="boundaryStyle"
  >
    <div
      class="r-v2-bg__layer r-v2-bg__layer--a"
      :class="{
        'r-v2-bg__layer--active': activeLayer === 'a',
        'r-v2-bg__layer--art': Boolean(layerA),
        'r-v2-za-glass-background': !layerA && !suppressFallback,
      }"
      :style="layerA ? { backgroundImage: `url('${layerA}')` } : {}"
    />
    <div
      class="r-v2-bg__layer r-v2-bg__layer--b"
      :class="{
        'r-v2-bg__layer--active': activeLayer === 'b',
        'r-v2-bg__layer--art': Boolean(layerB),
        'r-v2-za-glass-background': !layerB && !suppressFallback,
      }"
      :style="layerB ? { backgroundImage: `url('${layerB}')` } : {}"
    />
  </div>
  <div
    class="r-v2-bg__overlays"
    :class="{ 'r-v2-bg__overlays--bounded': start !== null }"
    :style="boundaryStyle"
  >
    <div
      class="r-v2-bg__overlay r-v2-bg__overlay--a"
      :class="{
        'r-v2-bg__overlay--active': activeLayer === 'a',
        'r-v2-bg__overlay--art': Boolean(layerA),
      }"
    />
    <div
      class="r-v2-bg__overlay r-v2-bg__overlay--b"
      :class="{
        'r-v2-bg__overlay--active': activeLayer === 'b',
        'r-v2-bg__overlay--art': Boolean(layerB),
      }"
    />
  </div>
</template>

<style scoped>
:deep(.r-v2-bg__layer--a),
:deep(.r-v2-bg__layer--b) {
  opacity: 0;
}
:deep(.r-v2-bg__layer--active) {
  opacity: 1;
}
</style>
