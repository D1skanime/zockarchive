<script setup lang="ts">
import { ZABtn, ZASlider } from "@v2/lib";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { RomOwnedMediaSchema } from "@/__generated__";
import type { GamepadButtonEventDetail } from "@/v2/composables/useGamepad";

const props = defineProps<{
  medium: RomOwnedMediaSchema;
  url: string;
  canManage: boolean;
  saving: boolean;
}>();
const emit = defineEmits<{
  save: [mediaId: number, focusX: number, focusY: number];
  reset: [mediaId: number];
}>();
const { t } = useI18n();
const preview = ref<HTMLElement | null>(null);
const xCoordinate = ref<HTMLElement | null>(null);
const yCoordinate = ref<HTMLElement | null>(null);
const intrinsicSize = ref<{ width: number; height: number } | null>(null);
const focusStep = 1;

const storedFocus = computed(() => ({
  x: props.medium.focus_x ?? 50,
  y: props.medium.focus_y ?? 30,
}));
const focusX = ref(storedFocus.value.x);
const focusY = ref(storedFocus.value.y);
const markerStyle = computed(() => ({
  left: `${focusX.value}%`,
  top: `${focusY.value}%`,
}));

function clamp(value: number) {
  return Math.min(100, Math.max(0, value));
}

function setFocus(x: number, y: number) {
  focusX.value = clamp(x);
  focusY.value = clamp(y);
}

const focusXModel = computed({
  get: () => focusX.value,
  set: (value: number) => setFocus(value, focusY.value),
});
const focusYModel = computed({
  get: () => focusY.value,
  set: (value: number) => setFocus(focusX.value, value),
});

function saveFocus() {
  if (props.saving) return;
  setFocus(focusX.value, focusY.value);
  emit("save", props.medium.id, focusX.value, focusY.value);
}

function resetFocus() {
  if (props.saving) return;
  setFocus(50, 30);
  emit("reset", props.medium.id);
}

watch(storedFocus, ({ x, y }) => setFocus(x, y));

function onGamepadButton(event: Event) {
  if (props.saving) return;
  const detail = (event as CustomEvent<GamepadButtonEventDetail>).detail;
  const direction = detail?.name;
  if (direction !== "dpad-left" && direction !== "dpad-right") return;

  const change = direction === "dpad-left" ? -focusStep : focusStep;
  const focused = document.activeElement;
  if (xCoordinate.value?.contains(focused)) {
    setFocus(focusX.value + change, focusY.value);
  } else if (yCoordinate.value?.contains(focused)) {
    setFocus(focusX.value, focusY.value + change);
  }
}

onMounted(() => window.addEventListener("gamepad:buttondown", onGamepadButton));
onBeforeUnmount(() =>
  window.removeEventListener("gamepad:buttondown", onGamepadButton),
);

function updateIntrinsicSize(event: Event) {
  const element = event.currentTarget as HTMLImageElement | HTMLVideoElement;
  const width =
    "naturalWidth" in element ? element.naturalWidth : element.videoWidth;
  const height =
    "naturalHeight" in element ? element.naturalHeight : element.videoHeight;
  intrinsicSize.value = width > 0 && height > 0 ? { width, height } : null;
}

function savePointerFocus(event: MouseEvent) {
  const bounds = preview.value?.getBoundingClientRect();
  const size = intrinsicSize.value;
  if (!bounds || !size || props.saving) return;

  const scale = Math.min(
    bounds.width / size.width,
    bounds.height / size.height,
  );
  const mediaWidth = size.width * scale;
  const mediaHeight = size.height * scale;
  const insetX = (bounds.width - mediaWidth) / 2;
  const insetY = (bounds.height - mediaHeight) / 2;
  const pointerX = event.clientX - bounds.left;
  const pointerY = event.clientY - bounds.top;

  if (
    pointerX < insetX ||
    pointerX > insetX + mediaWidth ||
    pointerY < insetY ||
    pointerY > insetY + mediaHeight
  )
    return;

  setFocus(
    ((pointerX - insetX) / mediaWidth) * 100,
    ((pointerY - insetY) / mediaHeight) * 100,
  );
  saveFocus();
}
</script>

<template>
  <section v-if="canManage" class="r-v2-hero-focus">
    <div ref="preview" class="r-v2-hero-focus__preview">
      <ZABtn
        variant="plain"
        class="r-v2-hero-focus__media"
        type="button"
        :loading="saving"
        :aria-label="t('rom.hero-focus-set')"
        @click="savePointerFocus"
      >
        <video
          v-if="medium.mime_type === 'video/webm'"
          :src="url"
          muted
          loop
          autoplay
          playsinline
          aria-hidden="true"
          @loadedmetadata="updateIntrinsicSize"
        />
        <img
          v-else
          :src="url"
          :alt="medium.display_label"
          @load="updateIntrinsicSize"
        />
      </ZABtn>
      <span
        class="r-v2-hero-focus__marker"
        :style="markerStyle"
        aria-hidden="true"
      />
    </div>
    <div class="r-v2-hero-focus__actions d-flex flex-wrap ga-1">
      <label ref="xCoordinate" class="r-v2-hero-focus__coordinate">
        <span>{{ t("rom.hero-focus-set") }} X: {{ focusX }}%</span>
        <ZASlider
          v-model="focusXModel"
          :disabled="saving"
          value-position="right"
          value-suffix="%"
          :aria-label="`${t('rom.hero-focus-set')} X`"
        />
      </label>
      <label ref="yCoordinate" class="r-v2-hero-focus__coordinate">
        <span>{{ t("rom.hero-focus-set") }} Y: {{ focusY }}%</span>
        <ZASlider
          v-model="focusYModel"
          :disabled="saving"
          value-position="right"
          value-suffix="%"
          :aria-label="`${t('rom.hero-focus-set')} Y`"
        />
      </label>
      <ZABtn
        variant="text"
        size="small"
        :loading="saving"
        :disabled="saving"
        @click="saveFocus"
      >
        {{ t("rom.hero-focus-set") }}
      </ZABtn>
      <ZABtn variant="text" size="small" :disabled="saving" @click="resetFocus">
        {{ t("rom.hero-focus-reset") }}
      </ZABtn>
    </div>
  </section>
</template>

<style scoped>
.r-v2-hero-focus {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-1);
}
.r-v2-hero-focus__preview {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  border-radius: var(--r-radius-art);
  background: var(--r-color-cover-placeholder);
}
.r-v2-hero-focus__media {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  cursor: crosshair;
}
.r-v2-hero-focus__media:disabled {
  cursor: wait;
}
.r-v2-hero-focus__media img,
.r-v2-hero-focus__media video {
  width: 100%;
  height: 100%;
  object-fit: contain;
}
.r-v2-hero-focus__marker {
  position: absolute;
  width: var(--r-space-3);
  height: var(--r-space-3);
  border: var(--r-border-width) solid var(--r-color-fg);
  border-radius: var(--r-radius-pill);
  background: color-mix(in srgb, var(--r-color-brand-primary) 65%, transparent);
  box-shadow: 0 0 0 var(--r-border-width) var(--r-color-bg);
  pointer-events: none;
  transform: translate(-50%, -50%);
}
.r-v2-hero-focus__actions :deep(.r-btn) {
  min-height: var(--r-touch-target);
}
.r-v2-hero-focus__coordinate {
  display: flex;
  flex: 1 1 100%;
  flex-direction: column;
  gap: var(--r-space-1);
  color: var(--r-color-fg-muted);
  font-size: var(--r-font-size-sm);
}
</style>
