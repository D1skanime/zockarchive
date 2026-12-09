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
import { computed, ref, watch } from "vue";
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
const emit = defineEmits<{ "logo-error": [] }>();

const { t } = useI18n();
const detailsStyle = useBoxartStyle("details");
const faces = useBoxFaces(() => props.rom);
const box3dFailed = ref(false);
const tallLogo = ref(false);

watch(
  () => props.logoSrc,
  () => {
    tallLogo.value = false;
  },
);

function measureLogo(event: Event) {
  const logo = event.currentTarget as HTMLImageElement;
  tallLogo.value = logo.naturalHeight > logo.naturalWidth;
}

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
    :class="{
      'r-v2-det-cover--has-logo': Boolean(logoSrc),
      'r-v2-det-cover--tall-logo': tallLogo,
    }"
  >
    <h1 v-if="logoSrc" class="r-v2-det-cover__logo-heading">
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
  grid-template-rows: minmax(0, var(--r-det-logo-track-h)) auto;
}
.r-v2-det-cover__logo-heading {
  display: grid;
  place-items: center;
  align-self: end;
  inline-size: 100%;
  min-block-size: 0;
  block-size: var(--r-det-logo-art-h);
  margin: 0;
}
.r-v2-det-cover__logo {
  display: block;
  inline-size: 100%;
  block-size: 100%;
  object-fit: contain;
  object-position: center;
  filter: drop-shadow(var(--r-elev-2));
}
.r-v2-det-cover--tall-logo {
  /* The cover's flow track remains fixed. Tall artwork grows upward from the
     track's end, consuming the open upper area without moving the cover. */
  --r-det-logo-art-h: calc(var(--r-font-size-4xl) * 3.2);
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
