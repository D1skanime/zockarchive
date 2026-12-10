<script setup lang="ts">
// PrevNextNav: step to the previous / next game without going back to
// the gallery.
//
// A gallery arrival keeps that gallery's ordering, filters, and grouping.
// A directly opened ROM receives an alphabetical list for its platform.
// Provenance prevents an old gallery index from becoming the direct page's
// neighbour list.
import { ZABtn } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import { ROUTES } from "@/plugins/router";
import { useGalleryProvenance } from "@/v2/composables/useGalleryProvenance";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import storeGalleryRoms from "@/v2/stores/galleryRoms";

defineOptions({ inheritAttrs: false });

const props = defineProps<{
  romId: number;
  platformId: number;
  presentation?: "text" | "icon" | "stacked";
}>();

const { t } = useI18n();
const route = useRoute();
const router = useRouter();
const galleryRoms = storeGalleryRoms();
const { enteredFromGallery } = useGalleryProvenance();
const directPlatformRomIds = ref<number[]>([]);
let directLoadVersion = 0;

const romIdIndex = computed(() =>
  enteredFromGallery.value
    ? galleryRoms.romIdIndex
    : directPlatformRomIds.value,
);

watch(
  () => [enteredFromGallery.value, props.platformId] as const,
  async ([fromGallery]) => {
    const loadVersion = ++directLoadVersion;
    if (fromGallery) {
      directPlatformRomIds.value = [];
      return;
    }

    try {
      const { data } = await romApi.getRoms({
        platformIds: [props.platformId],
        limit: 1,
        orderBy: "name",
        orderDir: "asc",
        groupByMetaId: true,
        withCharIndex: false,
        withFilterValues: false,
        withTotal: false,
      });
      if (loadVersion === directLoadVersion) {
        directPlatformRomIds.value = data.rom_id_index ?? [];
      }
    } catch (error) {
      if (loadVersion === directLoadVersion) directPlatformRomIds.value = [];
      console.error("[PrevNextNav] unable to load platform neighbours", error);
    }
  },
  { immediate: true },
);

const position = computed(() => romIdIndex.value.indexOf(props.romId));

const visible = computed(
  () => position.value >= 0 && romIdIndex.value.length > 1,
);

const prevPosition = computed(() =>
  position.value > 0 ? position.value - 1 : null,
);
const nextPosition = computed(() =>
  position.value >= 0 && position.value < romIdIndex.value.length - 1
    ? position.value + 1
    : null,
);

// The neighbour's title, when its gallery window happens to be loaded.
// Turns the icon-only buttons into "where am I going" affordances; falls
// back to the generic label whenever the window isn't in cache.
function tooltipFor(position: number | null, fallback: string): string {
  if (position === null) return fallback;
  const rom = galleryRoms.getRomAt(position);
  return rom?.name || rom?.fs_name_no_ext || fallback;
}

const prevTooltip = computed(() =>
  tooltipFor(prevPosition.value, t("rom.previous-game")),
);
const nextTooltip = computed(() =>
  tooltipFor(nextPosition.value, t("rom.next-game")),
);

function go(position: number | null) {
  if (position === null) return;
  router.push({
    name: ROUTES.ROM,
    params: { rom: romIdIndex.value[position] },
    // Keep `?tab=` and friends so stepping through a list doesn't drop
    // the user back to Overview on every hop.
    query: route.query,
  });
}
</script>

<template>
  <div
    v-if="visible"
    class="prev-next-nav"
    :class="`prev-next-nav--${presentation ?? 'text'}`"
  >
    <ZABtn
      variant="outlined"
      :size="presentation === 'stacked' ? 'default' : 'small'"
      :icon="presentation === 'icon' ? 'mdi-chevron-left' : undefined"
      :prepend-icon="presentation === 'icon' ? undefined : 'mdi-chevron-left'"
      :disabled="prevPosition === null"
      :aria-label="t('rom.previous-game')"
      :tooltip="prevTooltip"
      tooltip-location="top"
      class="prev-next-nav__button"
      @click="go(prevPosition)"
    >
      <template v-if="presentation !== 'icon'">
        {{ t("rom.previous-game") }}
      </template>
    </ZABtn>
    <ZABtn
      variant="outlined"
      :size="presentation === 'stacked' ? 'default' : 'small'"
      :icon="presentation === 'icon' ? 'mdi-chevron-right' : undefined"
      :append-icon="presentation === 'icon' ? undefined : 'mdi-chevron-right'"
      :disabled="nextPosition === null"
      :aria-label="t('rom.next-game')"
      :tooltip="nextTooltip"
      tooltip-location="top"
      class="prev-next-nav__button"
      @click="go(nextPosition)"
    >
      <template v-if="presentation !== 'icon'">
        {{ t("rom.next-game") }}
      </template>
    </ZABtn>
  </div>
</template>

<style scoped>
.prev-next-nav {
  display: flex;
  align-items: center;
  gap: calc(var(--r-space-2) * var(--r-prev-next-scale, 1));
  flex-shrink: 0;
}
.prev-next-nav--stacked {
  inline-size: 100%;
}
.prev-next-nav--stacked .prev-next-nav__button {
  flex: 1 1 0;
  min-inline-size: 0;
  min-block-size: calc(var(--r-touch-target) * var(--r-prev-next-scale, 1));
}
.prev-next-nav :deep(.r-btn--small) {
  height: calc(32px * var(--r-prev-next-scale, 1));
  padding-inline: calc(12px * var(--r-prev-next-scale, 1));
  font-size: calc(13px * var(--r-prev-next-scale, 1));
}
.prev-next-nav :deep(.r-btn--small.r-btn--icon) {
  width: calc(32px * var(--r-prev-next-scale, 1));
  padding-inline: 0;
}
.prev-next-nav--stacked :deep(.r-btn--default) {
  height: calc(40px * var(--r-prev-next-scale, 1));
  padding-inline: calc(16px * var(--r-prev-next-scale, 1));
  font-size: calc(14px * var(--r-prev-next-scale, 1));
}
</style>
