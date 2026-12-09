<script setup lang="ts">
// GameHeader — right-column header for the details view.
// Four rows, top to bottom:
//   1. Title (+ previous / next game arrows on the right)
//   2. Meta (year · platform-icon + platform · verified ZATag)
//   3. Tags (regions + languages + custom tags) — ZATag primitive
//   4. GameActions (Play · Download · Favorite · Share · More)
//
// Metadata-provider links live in the Metadata tab, not the header.
// Genre/franchise belong in the Overview tab info grid.
import { ZAIcon, ZAPlatformIcon, ZATag, ZATooltip } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import GameActions from "@/v2/components/GameActions/GameActions.vue";
import MainSiblingToggle from "@/v2/components/GameDetails/MainSiblingToggle.vue";
import VersionSwitcher from "@/v2/components/GameDetails/VersionSwitcher.vue";
import { useGameActions } from "@/v2/composables/useGameActions";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

defineOptions({ inheritAttrs: false });

const { t } = useI18n();

const props = withDefaults(
  defineProps<{
    rom: DetailedRom;
    withHero?: boolean;
    title: string;
    platformLabel: string;
    verified: boolean;
    regions: string[];
    languages: string[];
    tags: string[];
  }>(),
  {
    withHero: false,
  },
);

const actions = useGameActions(() => props.rom);
const logoFailed = ref(false);
const activeLogoUrl = computed(() => props.rom.active_owned_logo_content_url);
watch(activeLogoUrl, () => {
  logoFailed.value = false;
});
</script>

<template>
  <div
    class="r-v2-det-header"
    :class="{ 'r-v2-det-header--with-hero': withHero }"
  >
    <div class="r-v2-det-header__title-row">
      <h1 class="r-v2-det-header__title">
        <img
          v-if="activeLogoUrl && !logoFailed"
          class="r-v2-det-header__logo"
          :src="activeLogoUrl"
          :alt="title"
          @error="logoFailed = true"
        />
        <span v-else>{{ title }}</span>
      </h1>
    </div>

    <div class="r-v2-det-header__meta">
      <router-link
        v-if="actions.platformPath.value"
        :to="actions.platformPath.value"
        class="r-v2-det-header__platform"
        :aria-label="t('platform.browse-platform', { platform: platformLabel })"
      >
        <ZAPlatformIcon
          :slug="rom.platform_slug"
          :fs-slug="rom.platform_fs_slug"
          :alt="platformLabel"
          :size="16"
        />
        {{ platformLabel }}
      </router-link>
      <span v-if="verified" class="r-v2-det-header__sep"> · </span>
      <!-- Icon-only verified indicator. The check decagram is a strong
           enough signal on its own; the "Verified" word was just noise
           in a row that's already mostly text. The tooltip spells out
           what "verified" means (a database hash match) so the badge
           isn't cryptic; the short label is the accessible name. -->
      <span
        v-if="verified"
        class="r-v2-det-header__verified"
        :aria-label="t('rom.verified-rom')"
        tabindex="0"
      >
        <ZAIcon icon="mdi-check-decagram" :size="18" color="success" />
        <ZATooltip
          :text="t('rom.verified-rom-hint')"
          location="top"
          activator="parent"
        />
      </span>

      <span
        v-if="regions.length || languages.length || tags.length"
        class="r-v2-det-header__sep"
      >
        ·
      </span>

      <span
        v-if="regions.length || languages.length || tags.length"
        class="r-v2-det-header__tags"
      >
        <ZATag
          v-for="r in regions"
          :key="`r-${r}`"
          :text="r"
          tone="info"
          size="small"
        />
        <ZATag
          v-for="l in languages"
          :key="`l-${l}`"
          :text="l"
          tone="brand"
          size="small"
        />
        <ZATag v-for="t in tags" :key="`t-${t}`" :text="t" size="small" />
      </span>
    </div>

    <div v-if="rom.sibling_roms.length > 0" class="r-v2-det-header__versions">
      <VersionSwitcher :rom="rom" />
      <MainSiblingToggle :rom="rom" />
    </div>

    <GameActions :rom="rom" :show-metrics="false" />
  </div>
</template>

<style scoped>
.r-v2-det-header {
  position: relative;
  z-index: 1;
  isolation: isolate;
  width: min(100%, 54rem);
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 24px 24px 28px;
  background: transparent;
}
/* The contrast field intentionally extends beyond the header's layout box and
   blurs at its perimeter. A gradient painted on the box itself is clipped at
   its rectangular bounds, which reads as a dark card over selected artwork. */
.r-v2-det-header--with-hero::before {
  content: "";
  position: absolute;
  z-index: -1;
  inset: -44px -72px;
  pointer-events: none;
  background: radial-gradient(
    ellipse 108% 145% at 12% 50%,
    color-mix(in srgb, var(--r-color-bg) 84%, transparent),
    color-mix(in srgb, var(--r-color-bg) 58%, transparent) 44%,
    transparent 78%
  );
  filter: blur(18px);
}

.r-v2-det-header__title-row {
  display: flex;
  align-items: flex-start;
  gap: 16px;
}

.r-v2-det-header__title {
  flex: 1;
  min-width: 0;
  font-size: var(--r-font-size-4xl);
  font-weight: var(--r-font-weight-extrabold);
  line-height: 1.1;
  letter-spacing: -0.02em;
  margin: 0 0 2px 0;
  color: var(--r-color-fg-heading);
  text-shadow: 0 2px 20px var(--r-color-title-shadow);
}
.r-v2-det-header__logo {
  display: block;
  max-width: 100%;
  /* Desktop detail branding is intentionally more prominent than the text
     fallback, while contain keeps both very wide and very tall game logos
     proportional inside the existing header column. */
  max-height: calc(var(--r-font-size-4xl) * 2.7);
  object-fit: contain;
  object-position: left center;
}

.r-v2-det-header__meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 13.5px;
  color: var(--r-color-fg-secondary);
}
.r-v2-det-header__sep {
  opacity: 0.3;
}
.r-v2-det-header__platform {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: inherit;
  text-decoration: none;
  cursor: pointer;
  border-radius: var(--r-radius-sm);
  transition: color 0.12s ease;
}
.r-v2-det-header__platform:hover {
  color: var(--r-color-fg);
}

.r-v2-det-header__verified {
  position: relative;
  display: inline-flex;
  align-items: center;
  line-height: 1;
}

.r-v2-det-header__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.r-v2-det-header__versions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
/* The capped desktop stage reserves room for the tab row. Compacting only the
   Hero header preserves the regular desktop and no-Hero detail layouts. */
html[data-bp~="md-and-up"] .r-v2-det-header--with-hero {
  gap: var(--r-space-1);
  padding-top: var(--r-space-1);
}
html[data-bp~="md-and-up"] .r-v2-det-header--with-hero .r-v2-det-header__logo {
  /* At the first-screen Hero cap a tall transparent logo can otherwise push
     the action row outside the stage. Relating its cap to the measured stage
     keeps the action baseline, rather than only this header's box, clear. */
  max-height: calc(var(--r-hero-stage-h) * 0.1);
}
html[data-bp~="md-and-up"] .r-v2-det-header--with-hero :deep(.game-actions) {
  margin-block: 0;
}
html[data-bp~="xs"] .r-v2-det-header__title {
  font-size: 20px;
}

/* Mobile: the cover sits centred above this header, so centre the title and
   its meta / tag rows to match instead of the desktop left-align. */
html[data-bp~="sm-and-down"] .r-v2-det-header {
  align-items: center;
  text-align: center;
  width: 100%;
  padding: 16px 14px;
  background: transparent;
}
html[data-bp~="sm-and-down"] .r-v2-det-header__title-row {
  flex-direction: column;
  align-items: center;
  align-self: stretch;
  gap: 10px;
}
html[data-bp~="sm-and-down"] .r-v2-det-header__meta,
html[data-bp~="sm-and-down"] .r-v2-det-header__tags,
html[data-bp~="sm-and-down"] .r-v2-det-header__versions {
  justify-content: center;
}
html[data-bp~="sm-and-down"] .r-v2-det-header__logo {
  margin: 0 auto;
  max-height: calc(var(--r-font-size-4xl) * 2);
  object-position: center;
}
</style>
