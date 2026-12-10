<script setup lang="ts">
// List view — master/detail layout.
//
// Left column: condensed list of matches (mini cover + title + provider
// chips). Right column: detail panel for the currently picked match —
// summary, source-cover picker and a sticky confirm.
// In xs the columns stack with the detail panel below the list.
import {
  ZABtn,
  ZAChip,
  ZAEmptyState,
  ZAIcon,
  ZAProgressCircular,
} from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import {
  type ConfirmPayload,
  firstAvailableCover,
  getMatchSources,
  learningLevelKey,
  learningReasonKeys,
  matchKey,
  steamGridDbGameUrl,
  type MatchSearchRom,
  type MatchedSource,
} from "@/v2/components/MatchRom/types";
import type { SimpleRom } from "@/v2/data/adapters/legacy/stores/roms";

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

const { t } = useI18n();

const selectedKey = ref<string | null>(null);
const selectedSource = ref<MatchedSource | undefined>(undefined);

const selectedMatch = computed<MatchSearchRom | null>(
  () => props.results.find((r) => matchKey(r) === selectedKey.value) ?? null,
);

const selectedSources = computed<MatchedSource[]>(() =>
  selectedMatch.value ? getMatchSources(selectedMatch.value) : [],
);

// Confirm gate — `selectedSource` is required only when the picked
// match actually has covers to choose from. Match results that ship
// without any provider cover (e.g. IGDB metadata-only entries) would
// otherwise leave the button permanently disabled.
const canConfirm = computed(
  () =>
    !!selectedMatch.value &&
    (selectedSources.value.length === 0 || !!selectedSource.value),
);

function providerLogos(
  r: MatchSearchRom,
): Array<{ name: string; logo: string }> {
  return getMatchSources(r).map((s) => ({ name: s.name, logo: s.logo_path }));
}

function learningReasons(r: MatchSearchRom): string[] {
  return learningReasonKeys(r);
}

function select(r: MatchSearchRom) {
  selectedKey.value = matchKey(r);
  const sources = getMatchSources(r);
  selectedSource.value = sources.length === 1 ? sources[0] : undefined;
}

function confirm() {
  if (!canConfirm.value || !selectedMatch.value) return;
  emit("confirm", {
    matchedRom: selectedMatch.value,
    cover: selectedSource.value,
  });
}

watch(
  () => props.results,
  () => {
    selectedKey.value = null;
    selectedSource.value = undefined;
  },
);
</script>

<template>
  <div v-if="searching" class="match-list__state">
    <ZAProgressCircular indeterminate :size="40" />
  </div>

  <ZAEmptyState
    v-else-if="searched && !results.length"
    icon="mdi-disc-alert"
    :title="t('common.no-results')"
    :hint="t('rom.results-found')"
  />

  <div v-else-if="!searched" class="match-list__state">
    <ZAEmptyState
      icon="mdi-magnify-scan"
      :title="t('rom.match-search-title')"
      :hint="t('rom.match-search-hint')"
    />
  </div>

  <div v-else class="match-list">
    <!-- ── Left: condensed list ──────────────────────────────── -->
    <ul
      class="match-list__list"
      role="listbox"
      :aria-label="t('common.search')"
    >
      <li
        v-for="(r, i) in results"
        :key="matchKey(r)"
        class="match-list__row-li"
        :style="{ '--i': i }"
      >
        <button
          type="button"
          class="match-list__row"
          :class="{
            'match-list__row--selected': selectedKey === matchKey(r),
          }"
          :aria-selected="selectedKey === matchKey(r)"
          @click="select(r)"
        >
          <span class="match-list__row-cover">
            <img
              v-if="firstAvailableCover(r)"
              :src="firstAvailableCover(r) ?? undefined"
              :alt="r.name ?? 'cover'"
            />
            <span v-else class="match-list__row-cover-placeholder">
              {{ (r.name ?? "?").charAt(0) }}
            </span>
          </span>
          <span class="match-list__row-meta">
            <span class="match-list__row-name">{{ r.name }}</span>
            <ZAChip
              v-if="r.learning_level"
              size="x-small"
              color="primary"
              class="match-list__learning-level"
            >
              {{ t(learningLevelKey(r.learning_level)) }}
            </ZAChip>
            <span class="match-list__row-chips">
              <span
                v-for="p in providerLogos(r)"
                :key="p.name"
                class="match-list__row-chip"
                :title="p.name"
              >
                <img :src="p.logo" :alt="p.name" />
              </span>
            </span>
          </span>
        </button>
      </li>
    </ul>

    <!-- ── Right: detail panel ───────────────────────────────── -->
    <Transition name="match-list-detail" mode="out-in">
      <section
        v-if="selectedMatch"
        :key="selectedKey ?? '_'"
        class="match-list__detail"
        :aria-label="t('rom.details')"
      >
        <header class="match-list__detail-head">
          <h3 class="match-list__detail-title">{{ selectedMatch.name }}</h3>
          <p v-if="selectedMatch.summary" class="match-list__detail-summary">
            {{ selectedMatch.summary }}
          </p>
          <div v-if="selectedMatch.learning_level" class="match-list__learning">
            <ZAChip size="small" color="primary">
              {{ t(learningLevelKey(selectedMatch.learning_level)) }}
            </ZAChip>
            <div
              v-if="learningReasons(selectedMatch).length"
              class="match-list__learning-reasons"
            >
              <ZAChip
                v-for="reason in learningReasons(selectedMatch)"
                :key="reason"
                size="x-small"
                variant="translucent"
              >
                {{ t(reason) }}
              </ZAChip>
            </div>
          </div>
          <a
            v-if="steamGridDbGameUrl(selectedMatch)"
            class="match-list__provider-link"
            :href="steamGridDbGameUrl(selectedMatch) ?? undefined"
            target="_blank"
            rel="noopener noreferrer"
          >
            SteamGridDB #{{ selectedMatch.sgdb_id }}
          </a>
        </header>

        <div class="match-list__detail-scroll">
          <p
            v-if="selectedSources.length > 1"
            class="match-list__sources-label"
          >
            {{ t("rom.pick-cover") }}
          </p>

          <p
            v-if="selectedSources.length === 0"
            class="match-list__sources-empty"
          >
            {{ t("rom.match-no-cover-info") }}
          </p>

          <div v-if="selectedSources.length" class="match-list__sources">
            <button
              v-for="(s, i) in selectedSources"
              :key="s.name"
              type="button"
              class="match-list__source"
              :class="{
                'match-list__source--selected': selectedSource?.name === s.name,
              }"
              :style="{ '--i': i }"
              @click="selectedSource = s"
            >
              <img
                :src="s.url_cover"
                :alt="s.name"
                class="match-list__source-img"
              />
              <span class="match-list__source-badge">
                <img :src="s.logo_path" :alt="s.name" />
              </span>
              <span
                v-if="selectedSource?.name === s.name"
                class="match-list__source-check"
                aria-hidden
              >
                <ZAIcon icon="mdi-check" size="14" />
              </span>
            </button>
          </div>
        </div>

        <div class="match-list__detail-foot">
          <div class="match-list__cta">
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

      <div v-else class="match-list__detail-empty">
        <ZAIcon icon="mdi-cursor-default-click-outline" size="44" />
        <p>{{ t("rom.match-select-prompt") }}</p>
      </div>
    </Transition>
  </div>
</template>

<style scoped src="./MatchRomBodyList.css"></style>
