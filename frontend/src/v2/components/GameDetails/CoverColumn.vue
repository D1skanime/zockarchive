<script setup lang="ts">
// CoverColumn — fixed-width left column wrapping the shared GameCover. The
// cover honours the details-page boxart style (falling back to the
// gallery-wide one), animates on hover, paints the procedural placeholder
// when empty, and is the destination of the shared-element morph from the
// GameCard the user clicked through from — all of that lives in GameCover
// now; this just sizes the column.
//
// When the resolved boxart style is the 3D box AND the rom has the full set
// of flat scans (front + back + spine, from ScreenScraper), the hero
// upgrades to the interactive ZABox3D the user can spin. Anything missing —
// a different style, an incomplete set, or a failed image — falls straight
// back to the flat GameCover.
//
// An owned game logo is rendered here rather than in the metadata header so
// the branded left column stays top-anchored when Hero artwork changes size.
// The logo gets its own bounded flow lane, keeping arbitrary source proportions
// clear of the cover without depending on paint order.
import { ZABox3D } from "@v2/lib";
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  watch,
} from "vue";
import { useI18n } from "vue-i18n";
import GameCover from "@/v2/components/shared/GameCover.vue";
import { useBoxFaces } from "@/v2/composables/useBoxFaces";
import { useBoxartStyle } from "@/v2/composables/useCoverArt";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

defineOptions({ inheritAttrs: false });

const props = defineProps<{
  rom: DetailedRom;
  alt: string;
  coverSrc?: string | null;
  logoSrc?: string | null;
}>();
const emit = defineEmits<{
  "logo-error": [];
  "projection-change": [coverBottom: number];
}>();

const { t } = useI18n();
const detailsStyle = useBoxartStyle("details");
const faces = useBoxFaces(() => props.rom);
const box3dFailed = ref(false);
const coverColumn = ref<HTMLElement | null>(null);
const coverSlot = ref<HTMLElement | null>(null);
const logoDimensions = ref<{ width: number; height: number } | null>(null);
const logoClearanceOffset = ref(0);
const baseSlotTop = ref<number | null>(null);
let layoutObserver: ResizeObserver | null = null;
let navigationBrand: HTMLElement | null = null;
let layoutResetPending = false;

watch(
  () => props.logoSrc,
  () => {
    logoDimensions.value = null;
    logoClearanceOffset.value = 0;
    scheduleLayoutReset();
  },
);

function measureLogo() {
  updateLayout();
}

function scheduleLayoutReset() {
  layoutResetPending = true;
  void nextTick(() => {
    baseSlotTop.value = null;
    layoutResetPending = false;
    updateLayout();
  });
}

function getBaseSlotTop(column: HTMLElement, slot: HTMLElement) {
  if (baseSlotTop.value !== null) return baseSlotTop.value;

  const content = column.closest<HTMLElement>(".r-v2-det__game-head-content");
  if (!content) return null;

  // Both rectangles belong to the same scrolling details tree. Their
  // difference is a layout-local position, so document scroll never changes
  // the anchor used to reserve room for the navigation brand.
  const slotTop =
    slot.getBoundingClientRect().top - content.getBoundingClientRect().top;
  const anchor = slotTop - logoClearanceOffset.value;
  if (!Number.isFinite(anchor)) return null;

  baseSlotTop.value = anchor;
  return anchor;
}

function updateLayout() {
  const column = coverColumn.value;
  const slot = coverSlot.value;
  if (!column || !slot || layoutResetPending) return;

  const logo = column.querySelector<HTMLImageElement>(".r-v2-det-cover__logo");
  const slotRect = slot.getBoundingClientRect();
  const gap = Number.parseFloat(getComputedStyle(column).rowGap) || 0;
  const slotAnchor = getBaseSlotTop(column, slot);
  if (slotAnchor === null) return;

  // The finite logo lane is measured from the pre-reservation local anchor.
  // It therefore remains stable after Media changes, observer callbacks, and
  // scrolling the gallery that selected the logo.
  const isMobile = document.documentElement.dataset.bp?.includes("sm-and-down");
  if (!isMobile && logo?.naturalWidth && logo.naturalHeight) {
    const availableHeight = Math.max(0, slotAnchor - gap);
    const scale = Math.min(
      slotRect.width / logo.naturalWidth,
      availableHeight / logo.naturalHeight,
    );
    logoDimensions.value = {
      width: logo.naturalWidth * scale,
      height: logo.naturalHeight * scale,
    };

    const brand = document.querySelector<HTMLElement>(
      ".r-v2-nav__logo .project-brand--navigation",
    );
    if (brand !== navigationBrand) {
      if (navigationBrand) layoutObserver?.unobserve(navigationBrand);
      navigationBrand = brand;
      if (navigationBrand) layoutObserver?.observe(navigationBrand);
    }

    const brandRect = brand?.getBoundingClientRect();
    const navBar = brand?.closest<HTMLElement>(".r-v2-nav-bar");
    const navRect = navBar?.getBoundingClientRect();
    const columnRect = column.getBoundingClientRect();
    const overlapsBrand =
      brandRect !== undefined &&
      brandRect.right > columnRect.left &&
      brandRect.left < columnRect.right;
    logoClearanceOffset.value =
      overlapsBrand && brandRect && navRect
        ? Math.max(
            0,
            brandRect.bottom -
              navRect.top +
              gap +
              logoDimensions.value.height +
              gap -
              slotAnchor,
          )
        : 0;
  } else {
    logoDimensions.value = null;
    logoClearanceOffset.value = 0;
  }

  // The clearance changes this grid item's local margin. Publish only after
  // Vue applies it so support clearance follows the painted cover bottom.
  void nextTick(() => {
    const updatedSlot = coverSlot.value;
    if (updatedSlot) {
      emit("projection-change", updatedSlot.getBoundingClientRect().bottom);
    }
  });
}

const logoStyle = computed(() =>
  logoDimensions.value === null
    ? undefined
    : {
        "--r-det-logo-art-w": `${logoDimensions.value.width}px`,
        "--r-det-logo-art-h": `${logoDimensions.value.height}px`,
      },
);
const coverColumnStyle = computed(() => ({
  "--r-det-logo-clearance": `${logoClearanceOffset.value}px`,
}));

onMounted(() => {
  layoutObserver = new ResizeObserver(() => updateLayout());
  if (coverColumn.value) layoutObserver.observe(coverColumn.value);
  if (coverSlot.value) layoutObserver.observe(coverSlot.value);
  window.addEventListener("resize", scheduleLayoutReset);
  updateLayout();
});

onBeforeUnmount(() => {
  window.removeEventListener("resize", scheduleLayoutReset);
  layoutObserver?.disconnect();
  layoutObserver = null;
  navigationBrand = null;
});

// Resolved faces, or null when the interactive box can't / shouldn't render.
// Returning the concrete object keeps the template free of non-null asserts.
const box3d = computed(() => {
  if (detailsStyle.value !== "box3d_path" || box3dFailed.value) return null;
  const f = faces.value;
  if (!f.complete || !f.front || !f.back || !f.spine) return null;
  return { front: f.front, back: f.back, spine: f.spine };
});
</script>

<template>
  <div
    class="r-v2-det-cover"
    :class="{ 'r-v2-det-cover--has-logo': Boolean(logoSrc) }"
    :style="coverColumnStyle"
    ref="coverColumn"
  >
    <div ref="coverSlot" class="r-v2-det-cover__cover-slot">
      <h1
        v-if="logoSrc"
        class="r-v2-det-cover__logo-heading"
        :style="logoStyle"
      >
        <img
          class="r-v2-det-cover__logo"
          :src="logoSrc"
          :alt="alt"
          @load="measureLogo"
          @error="emit('logo-error')"
        />
      </h1>
      <ZABox3D
        v-if="box3d"
        class="r-v2-det-cover__box3d"
        :front="box3d.front"
        :back="box3d.back"
        :spine="box3d.spine"
        :alt="t('rom.box3d-alt', { title: alt })"
        @error="box3dFailed = true"
      />
      <GameCover
        v-else
        class="r-v2-det-cover__art"
        :rom="rom"
        :title="alt"
        :cover-src="coverSrc"
        :identified="rom.is_identified"
        :morph-id="rom.id"
        style-context="details"
        morph-static
        hover-motion
      />
    </div>
  </div>
</template>

<style scoped>
.r-v2-det-cover {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-content: start;
  row-gap: var(--r-space-3);
  flex-shrink: 0;
  align-self: flex-start;
  /* No sticky needed: GameDetails fits the main viewport exactly and only
     the inner tab panel scrolls. */
  padding-top: 0;
  width: var(--r-cover-w);
}
.r-v2-det-cover--has-logo {
  --r-det-logo-track-h: calc(var(--r-font-size-4xl) * 2.2);
  --r-det-logo-art-h: var(--r-det-logo-track-h);
  margin-block-start: var(--r-det-logo-clearance, 0px);
  padding-top: calc(var(--r-det-logo-track-h) + var(--r-space-3));
}
.r-v2-det-cover__logo-heading {
  display: grid;
  place-items: center;
  inline-size: 100%;
  block-size: var(--r-det-logo-art-h);
  margin: 0;
  position: absolute;
  inset-inline: 0;
  bottom: calc(100% + var(--r-space-3));
}
.r-v2-det-cover__logo {
  display: block;
  inline-size: var(--r-det-logo-art-w, auto);
  block-size: var(--r-det-logo-art-h);
  max-inline-size: none;
  max-block-size: none;
  object-fit: contain;
  object-position: center;
  filter: drop-shadow(var(--r-elev-2));
}
.r-v2-det-cover__cover-slot {
  position: relative;
  min-width: 0;
}
.r-v2-det-cover__cover-slot > :deep(.game-cover) {
  width: 100%;
}
/* Larger radius than the gallery card (this is the hero cover). */
.r-v2-det-cover__art {
  --r-cover-radius: var(--r-radius-lg);
}

/* Stacked layout (sm-and-down): the cover sits centred above the info
   column at a readable hero size instead of the old ~100px side rail. */
html[data-bp~="sm-and-down"] .r-v2-det-cover {
  width: clamp(160px, 50vw, 260px);
  align-self: center;
  padding-top: 0;
}
html[data-bp~="sm-and-down"] .r-v2-det-cover--has-logo {
  --r-det-logo-art-h: var(--r-det-logo-track-h);
}
</style>
