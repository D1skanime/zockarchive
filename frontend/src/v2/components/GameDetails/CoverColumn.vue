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
// With Hero artwork, an owned game logo belongs in this left column so its
// branded frame and cover retain one normal-flow contract. Without a Hero the
// header renders that same logo in its title position instead. The frame keeps
// arbitrary source proportions clear of the cover without paint-order rules.
import { ZABox3D } from "@v2/lib";
import { computed, ref } from "vue";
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
}>();

const { t } = useI18n();
const detailsStyle = useBoxartStyle("details");
const faces = useBoxFaces(() => props.rom);
const box3dFailed = ref(false);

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
  >
    <h1 v-if="logoSrc" class="r-v2-det-cover__logo-heading">
      <img
        class="r-v2-det-cover__logo"
        :src="logoSrc"
        :alt="alt"
        @error="emit('logo-error')"
      />
    </h1>
    <div class="r-v2-det-cover__cover-slot">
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
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: var(--r-det-logo-cover-gap, 0px);
  flex-shrink: 0;
  align-self: flex-start;
  /* No sticky needed: GameDetails fits the main viewport exactly and only
     the inner tab panel scrolls. */
  padding-top: 0;
  width: var(--r-det-cover-w);
}
.r-v2-det-cover--has-logo {
  --r-det-logo-cover-gap: var(--r-layout-detail-hero-logo-cover-gap);
}
.r-v2-det-cover__logo-heading {
  display: flex;
  align-items: flex-end;
  justify-content: center;
  inline-size: var(--r-det-hero-logo-frame-w);
  block-size: var(--r-det-hero-logo-frame-h);
  margin: 0;
}
.r-v2-det-cover__logo {
  display: block;
  inline-size: auto;
  block-size: auto;
  max-inline-size: 100%;
  max-block-size: 100%;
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

/* The 900px detail boundary keeps the logo frame and cover in normal flow,
   so arbitrary artwork proportions cannot change the stacked header geometry. */
html[data-bp~="detail-stacked"] .r-v2-det-cover {
  width: min(
    calc(
      var(--r-layout-detail-hero-logo-mobile-frame-max-width) *
        var(--r-det-scale)
    ),
    100%
  );
  align-items: center;
  align-self: center;
}
html[data-bp~="detail-stacked"] .r-v2-det-cover--has-logo {
  --r-det-logo-cover-gap: var(--r-layout-detail-hero-logo-cover-gap);
}
html[data-bp~="detail-stacked"] .r-v2-det-cover__logo-heading {
  inline-size: min(
    calc(
      var(--r-layout-detail-hero-logo-mobile-frame-max-width) *
        var(--r-det-scale)
    ),
    100%
  );
  block-size: calc(
    var(--r-layout-detail-hero-logo-mobile-frame-height) * var(--r-det-scale)
  );
}
html[data-bp~="detail-stacked"] .r-v2-det-cover__cover-slot {
  width: calc(
    var(--r-layout-detail-cover-width-stacked-tablet) * var(--r-det-scale)
  );
}
html[data-bp~="detail-stacked"][data-bp~="xs"] .r-v2-det-cover__cover-slot {
  width: calc(
    var(--r-layout-detail-cover-width-stacked-mobile) * var(--r-det-scale)
  );
}
</style>
