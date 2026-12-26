<script setup lang="ts">
// Grid view — gallery-style layout.
//
// Grid of result cards stays visible at all times. Clicking a card
// lifts it, blurs the rest of the grid and overlays a focused panel
// over the body with a cover-source picker and confirm action. Click
// the backdrop or press Esc to close.
import {
  ZABtn,
  ZACheckbox,
  ZAChip,
  ZAEmptyState,
  ZAIcon,
  ZAProgressCircular,
} from "@v2/lib";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import GameCard from "@/v2/components/GameCard/GameCard.vue";
import {
  type ConfirmPayload,
  firstAvailableCover,
  getMatchSources,
  getMatchedProviders,
  learningLevelKey,
  learningReasonKeys,
  matchKey,
  steamGridDbGameUrl,
  type MatchSearchRom,
  type MatchProviderKey,
  type MatchedSource,
} from "@/v2/components/MatchRom/types";
import { resolveDescription } from "@/v2/composables/useManualDescription";
import type { SimpleRom } from "@/v2/data/adapters/legacy/stores/roms";
import {
  type EscapableEntry,
  popEscapable,
  pushEscapable,
} from "@/v2/lib/overlays/ZADialog/escapeStack";

defineOptions({ inheritAttrs: false });

const props = defineProps<{
  rom: SimpleRom | null;
  results: MatchSearchRom[];
  searching: boolean;
  searched: boolean;
}>();

const emit = defineEmits<{
  (e: "confirm", payload: ConfirmPayload): void;
}>();

const { locale, t } = useI18n();

const activeKey = ref<string | null>(null);
const selectedSource = ref<MatchedSource | undefined>(undefined);
const selectedProviders = ref<MatchProviderKey[]>([]);

const activeMatch = computed<MatchSearchRom | null>(
  () => props.results.find((r) => matchKey(r) === activeKey.value) ?? null,
);

const activeSources = computed<MatchedSource[]>(() =>
  activeMatch.value ? getMatchSources(activeMatch.value) : [],
);

// Confirm gate — `selectedSource` is required only when the picked
// match actually has covers to choose from. Match results that ship
// without any provider cover (e.g. IGDB metadata-only entries) would
// otherwise leave the button permanently disabled.
const canConfirm = computed(
  () =>
    !!activeMatch.value &&
    (activeSources.value.length === 0 || !!selectedSource.value) &&
    (getMatchedProviders(activeMatch.value).length === 0 ||
      selectedProviders.value.length > 0),
);

function open(r: MatchSearchRom) {
  activeKey.value = matchKey(r);
  const sources = getMatchSources(r);
  selectedSource.value = sources.length === 1 ? sources[0] : undefined;
  selectedProviders.value =
    r.learning_level === "open"
      ? []
      : getMatchedProviders(r).map(({ key }) => key);
}

function close() {
  activeKey.value = null;
  selectedSource.value = undefined;
  selectedProviders.value = [];
}

function confirm() {
  if (!canConfirm.value || !activeMatch.value) return;
  emit("confirm", {
    matchedRom: activeMatch.value,
    cover: selectedSource.value,
    confirmedProviders: selectedProviders.value,
  });
}

function learningReasons(r: MatchSearchRom): string[] {
  return learningReasonKeys(r);
}

function providerIdentity(
  r: MatchSearchRom,
  provider: MatchProviderKey,
): string {
  const identifiers: Record<
    MatchProviderKey,
    string | number | null | undefined
  > = {
    igdb: r.igdb_id,
    steam: r.steam_id,
    moby: r.moby_id,
    ss: r.ss_id,
    flashpoint: r.flashpoint_id,
    launchbox: r.launchbox_id,
    libretro: r.libretro_id,
  };
  return `${getMatchedProviders(r).find((entry) => entry.key === provider)?.label} #${identifiers[provider]}`;
}

function sourceDescriptions(r: MatchSearchRom) {
  return [
    r.ss_id
      ? {
          provider: "ScreenScraper",
          text: resolveDescription({
            ssMetadata: r.ss_metadata,
            provider: "screenscraper",
            locale: locale.value,
          }).text,
        }
      : null,
    r.steam_id
      ? {
          provider: "Steam",
          text: resolveDescription({
            steamMetadata: r.steam_metadata,
            provider: "steam",
            locale: locale.value,
          }).text,
        }
      : null,
  ].filter(
    (entry): entry is { provider: string; text: string } => !!entry?.text,
  );
}

// When the focus overlay is open it registers on the shared escape
// stack — pressing Esc dismisses just the overlay, leaving the parent
// ZADialog open (the user can press Esc again to close that). Without
// the stack, the dialog's own global Esc listener would fire first
// and close everything at once.
const overlayEscEntry: EscapableEntry = {
  close: () => close(),
  persistent: false,
};
watch(activeKey, (value) => {
  if (value !== null) pushEscapable(overlayEscEntry);
  else popEscapable(overlayEscEntry);
});
onBeforeUnmount(() => popEscapable(overlayEscEntry));

watch(
  () => props.results,
  () => close(),
);
</script>

<template>
  <div v-if="searching" class="match-grid__state">
    <ZAProgressCircular indeterminate :size="40" />
  </div>

  <ZAEmptyState
    v-else-if="searched && !results.length"
    icon="mdi-disc-alert"
    :title="t('common.no-results')"
    :hint="t('rom.results-found')"
  />

  <div v-else-if="!searched" class="match-grid__state">
    <ZAEmptyState
      icon="mdi-magnify-scan"
      :title="t('rom.match-search-title')"
      :hint="t('rom.match-search-hint')"
    />
  </div>

  <div v-else class="match-grid">
    <div
      class="match-grid__grid"
      :class="{ 'match-grid__grid--dim': activeKey !== null }"
      :inert="activeKey !== null ? true : undefined"
    >
      <!-- Wrapper carries the stagger animation. We can't paint it
           directly on GameCard because its root is a dynamic
           `<component :is>` and the scoped `data-v` hash doesn't
           always reach the inner element — the animation rule never
           matches. A plain <div> in this template's own scope
           sidesteps that and acts as the grid cell, while GameCard
           sits inside at its natural width. -->
      <div
        v-for="(r, i) in results"
        :key="matchKey(r)"
        class="match-grid__card-cell"
        :style="{ '--i': i }"
      >
        <GameCard
          :rom="r as unknown as SimpleRom"
          :cover-src="firstAvailableCover(r)"
          static
          class="match-grid__card"
          :class="{ 'match-grid__card--active': activeKey === matchKey(r) }"
          @click="open(r)"
        />
      </div>
    </div>

    <Transition name="match-grid">
      <div v-if="activeMatch" class="match-grid__overlay">
        <!-- Full-area scrim is a real <button> so clicking the dim
             area dismisses the overlay without tripping the lint
             rule for click handlers on static elements. Tab-index -1
             keeps it out of the focus order; Escape (handled globally
             above) is the keyboard equivalent. -->
        <button
          type="button"
          class="match-grid__scrim"
          tabindex="-1"
          :aria-label="t('common.close')"
          @click="close"
        />
        <section class="match-grid__panel" :aria-label="t('rom.details')">
          <header class="match-grid__head">
            <h3 class="match-grid__title">{{ activeMatch.name }}</h3>
            <ZABtn
              icon="mdi-close"
              size="small"
              variant="outlined"
              :aria-label="t('common.close')"
              :tooltip="t('common.close')"
              @click="close"
            />
          </header>

          <p v-if="activeMatch.summary" class="match-grid__summary">
            {{ activeMatch.summary }}
          </p>
          <p class="text-caption">
            {{ t("common.platform") }} #{{ activeMatch.platform_id }}
          </p>
          <div
            v-if="sourceDescriptions(activeMatch).length > 1"
            class="d-flex flex-column ga-1"
          >
            <p class="text-caption mb-0">
              {{ t("rom.metadata-sources-label") }}
            </p>
            <p
              v-for="description in sourceDescriptions(activeMatch)"
              :key="description.provider"
              class="text-caption mb-0"
            >
              <strong>{{ description.provider }}:</strong>
              {{ description.text }}
            </p>
          </div>
          <div v-if="activeMatch.learning_level" class="match-grid__learning">
            <ZAChip size="small" color="primary">
              {{ t(learningLevelKey(activeMatch.learning_level)) }}
            </ZAChip>
            <div
              v-if="learningReasons(activeMatch).length"
              class="match-grid__learning-reasons"
            >
              <ZAChip
                v-for="reason in learningReasons(activeMatch)"
                :key="reason"
                size="x-small"
                variant="translucent"
              >
                {{ t(reason) }}
              </ZAChip>
            </div>
          </div>
          <a
            v-if="steamGridDbGameUrl(activeMatch)"
            class="match-grid__provider-link"
            :href="steamGridDbGameUrl(activeMatch) ?? undefined"
            target="_blank"
            rel="noopener noreferrer"
          >
            SteamGridDB #{{ activeMatch.sgdb_id }}
          </a>

          <div
            v-if="getMatchedProviders(activeMatch).length"
            class="d-flex flex-column ga-1"
          >
            <p class="text-caption mb-0">
              {{ t("rom.metadata-providers") }}
            </p>
            <ZACheckbox
              v-for="provider in getMatchedProviders(activeMatch)"
              :key="provider.key"
              :model-value="selectedProviders.includes(provider.key)"
              :label="providerIdentity(activeMatch, provider.key)"
              size="sm"
              @update:model-value="
                (selected) =>
                  (selectedProviders = selected
                    ? [...selectedProviders, provider.key]
                    : selectedProviders.filter((key) => key !== provider.key))
              "
            />
          </div>

          <p v-if="activeSources.length > 1" class="match-grid__sources-label">
            {{ t("rom.pick-cover") }}
          </p>

          <p
            v-if="activeSources.length === 0"
            class="match-grid__sources-empty"
          >
            {{ t("rom.match-no-cover-info") }}
          </p>

          <div v-if="activeSources.length" class="match-grid__sources">
            <button
              v-for="(s, i) in activeSources"
              :key="s.name"
              type="button"
              class="match-grid__source"
              :class="{
                'match-grid__source--selected': selectedSource?.name === s.name,
              }"
              :style="{ '--i': i }"
              @click="selectedSource = s"
            >
              <img
                :src="s.url_cover"
                :alt="s.name"
                class="match-grid__source-img"
              />
              <span class="match-grid__source-badge">
                <img :src="s.logo_path" :alt="s.name" />
              </span>
              <span
                v-if="selectedSource?.name === s.name"
                class="match-grid__source-check"
                aria-hidden
              >
                <ZAIcon icon="mdi-check" size="14" />
              </span>
            </button>
          </div>

          <div class="match-grid__footer">
            <div class="match-grid__cta">
              <ZABtn
                variant="flat"
                color="primary"
                prepend-icon="mdi-check"
                :disabled="!canConfirm"
                @click="confirm"
              >
                {{ t("rom.match-this-game") }}
              </ZABtn>
            </div>
          </div>
        </section>
      </div>
    </Transition>
  </div>
</template>

<style scoped src="./MatchRomBodyGrid.css"></style>
