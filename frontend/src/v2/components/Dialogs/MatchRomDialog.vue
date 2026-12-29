<script setup lang="ts">
// This shell coordinates manual matching while focused modules own filtering and controls.
import { ZAAlert, ZABtn, ZADialog, ZASpinner } from "@v2/lib";
import type { Emitter } from "mitt";
import { computed, inject, onBeforeUnmount, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import type { Events } from "@/types/emitter";
import MatchRomBodyGrid from "@/v2/components/MatchRom/MatchRomBodyGrid.vue";
import MatchRomBodyList from "@/v2/components/MatchRom/MatchRomBodyList.vue";
import MatchRomProviderWarning from "@/v2/components/MatchRom/MatchRomProviderWarning.vue";
import MatchRomToolbar from "@/v2/components/MatchRom/MatchRomToolbar.vue";
import { matchSearchResults } from "@/v2/components/MatchRom/matchSearchResults";
import { matchSuccessMessage } from "@/v2/components/MatchRom/matchSuccessMessage";
import { getPcCandidateCover } from "@/v2/components/MatchRom/types";
import type {
  ConfirmPayload,
  MatchSearchRom,
  MatchVariant,
  PcMatchTarget,
} from "@/v2/components/MatchRom/types";
import { useMatchRomSourceFilters } from "@/v2/components/MatchRom/useMatchRomSourceFilters";
import { useBreakpoint } from "@/v2/composables/useBreakpoint";
import { useClassicMatchUpdate } from "@/v2/composables/useClassicMatchUpdate";
import { resolveDescription } from "@/v2/composables/useManualDescription";
import { useMatchRomFeedback } from "@/v2/composables/useMatchRomFeedback";
import { useMetadataMatchLanguage } from "@/v2/composables/useMetadataMatchLanguage";
import { useOwnedMediaRefresh } from "@/v2/composables/useOwnedMediaRefresh";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import romApi, {
  type PcMatcherCandidate,
} from "@/v2/data/adapters/legacy/services/api/rom";
import storeRoms, {
  type SimpleRom,
} from "@/v2/data/adapters/legacy/stores/roms";
import "./MatchRomDialog.css";

defineOptions({ inheritAttrs: false });

const { t, locale } = useI18n();
const matchLanguage = useMetadataMatchLanguage();
const candidateQuery = ref("");
const consoleExpectedVersion = ref<string>();
const { lgAndUp } = useBreakpoint();
const show = ref(false);
const rom = ref<SimpleRom | null>(null);
const pcTarget = ref<PcMatchTarget | null>(null);
const pcRefresh = ref<(() => void | Promise<void>) | null>(null);
const pcExpectedVersion = ref<string | null>(null);
const pcCandidates = ref(new Map<number, PcMatcherCandidate>());
const romsStore = storeRoms();
const searching = ref(false);
// Keep the dialog modal until its mutation settles, preventing duplicate
// matches while the canonical ROM may already have changed.
const matching = ref(false);
const route = useRoute();
const searchText = ref("");
const searchBy = ref<"Name" | "ID">("Name");
const searched = ref(false);
const matchedRoms = ref<MatchSearchRom[]>([]);
const providerWarningHeader = ref("");
const emitter = inject<Emitter<Events>>("emitter");
const snackbar = useSnackbar();
const {
  matchError,
  resetMatchFeedback,
  showMediaPublicationError,
  showUpdateError,
} = useMatchRomFeedback(t, snackbar);
const { recoverProviderMediaConflict } = useOwnedMediaRefresh();
const { submitClassicMatch } = useClassicMatchUpdate();

// Both bodies share one result source, so changing the presentation must not
// rerun a provider search or discard the selected candidate.
const variant = ref<MatchVariant>("grid");

const variantComponent = computed(() =>
  variant.value === "list" ? MatchRomBodyList : MatchRomBodyGrid,
);
const { filteredMatchedRoms, sourceFilters, toggleSourceFilter } =
  useMatchRomSourceFilters(matchedRoms, pcCandidates);

const openHandler = (payload: Events["showMatchRomDialog"]) => {
  const romToSearch = "rom" in payload ? payload.rom : payload;
  matchLanguage.reset();
  searching.value = false;
  matching.value = false;
  resetMatchFeedback();
  pcTarget.value = null;
  pcRefresh.value = null;
  pcExpectedVersion.value = null;
  pcCandidates.value = new Map();
  rom.value = romToSearch;
  show.value = true;
  matchedRoms.value = [];
  providerWarningHeader.value = "";
  searched.value = false;
  searchText.value =
    "rom" in payload
      ? payload.searchText
      : romToSearch.is_identified
        ? (romToSearch.name ?? "")
        : romToSearch.fs_name_no_tags;
};
emitter?.on("showMatchRomDialog", openHandler);
const openPcHandler = ({ target, refresh }: Events["showPcMatchRomDialog"]) => {
  matchLanguage.reset();
  searching.value = false;
  matching.value = false;
  resetMatchFeedback();
  pcTarget.value = target;
  pcRefresh.value = refresh;
  pcExpectedVersion.value = null;
  pcCandidates.value = new Map();
  rom.value = null;
  show.value = true;
  matchedRoms.value = [];
  providerWarningHeader.value = "";
  searched.value = false;
  searchText.value = target.label;
};
emitter?.on("showPcMatchRomDialog", openPcHandler);
onBeforeUnmount(() => {
  matchLanguage.reset();
  emitter?.off("showMatchRomDialog", openHandler);
  emitter?.off("showPcMatchRomDialog", openPcHandler);
});

async function searchRom() {
  if ((!rom.value && !pcTarget.value) || matching.value) return;
  const capture = matchLanguage.begin(locale.value);
  const metadataLocale = capture.metadataLocale;
  const query = searchText.value;
  const expectedVersion = rom.value?.updated_at;
  matchedRoms.value = [];
  pcCandidates.value = new Map();
  providerWarningHeader.value = "";

  const inputElement = document.getElementById("r-v2-match-search");
  inputElement?.blur();

  searching.value = true;
  try {
    if (pcTarget.value) {
      const result =
        pcTarget.value.kind === "component"
          ? await romApi.searchPcComponentMetadataCandidates({
              romId: pcTarget.value.romId,
              componentId: pcTarget.value.componentId,
              query,
              metadataLocale,
            })
          : await romApi.searchPcMetadataCandidates({
              romId: pcTarget.value.romId,
              query,
              metadataLocale,
            });
      if (!matchLanguage.accept(capture)) return;
      candidateQuery.value = query;
      pcExpectedVersion.value = result.expectedVersion;
      pcCandidates.value = new Map(
        result.candidates.map((candidate, index) => [index + 1, candidate]),
      );
      matchedRoms.value = result.candidates.map((candidate, index) => ({
        id: index + 1,
        platform_id: 0,
        name: candidate.title,
        steam_metadata: candidate.steam_metadata,
        summary:
          resolveDescription({
            steamMetadata: candidate.steam_metadata,
            provider: candidate.provider === "steam" ? "steam" : null,
            locale: metadataLocale,
          }).text ?? undefined,
        is_unidentified: false,
        is_identified: true,
        ...(candidate.provider === "igdb" ? { igdb_id: index + 1 } : {}),
        ...(() => {
          const cover = getPcCandidateCover(candidate);
          return cover ? { [cover.field]: cover.url } : {};
        })(),
        ...(candidate.provider === "moby" ? { moby_id: index + 1 } : {}),
        ...(candidate.provider === "screenscraper" ? { ss_id: index + 1 } : {}),
        ...(candidate.provider === "launchbox"
          ? { launchbox_id: index + 1 }
          : {}),
        ...(candidate.provider === "flashpoint"
          ? { flashpoint_id: String(index + 1) }
          : {}),
        ...(candidate.provider === "libretro"
          ? { libretro_id: String(index + 1) }
          : {}),
      }));
    } else if (rom.value) {
      const response = await romApi.searchRom({
        romId: rom.value.id,
        searchTerm: searchText.value,
        searchBy: searchBy.value,
        metadataLocale,
      });
      if (!matchLanguage.accept(capture)) return;
      candidateQuery.value = query;
      consoleExpectedVersion.value = expectedVersion;
      providerWarningHeader.value =
        response.headers["x-zockarchive-provider-warnings"] ?? "";
      matchedRoms.value = matchSearchResults(response.data, metadataLocale);
    }
  } catch (error: unknown) {
    if (!matchLanguage.isCurrent(capture)) return;
    const axiosErr = error as { response?: { data?: { detail?: string } } };
    snackbar.error(axiosErr.response?.data?.detail ?? t("rom.search-failed"), {
      icon: "mdi-close-circle",
    });
  } finally {
    if (matchLanguage.isCurrent(capture)) {
      searching.value = false;
      searched.value = true;
    }
  }
}

async function onBodyConfirm(payload: ConfirmPayload) {
  if ((!rom.value && !pcTarget.value) || matching.value) return;
  const capture = matchLanguage.accepted.value;
  if (!capture || !matchedRoms.value.includes(payload.matchedRom)) return;
  const metadataLocale = capture.metadataLocale;
  const refresh = pcRefresh.value;
  matching.value = true;
  resetMatchFeedback();

  if (pcTarget.value) {
    const candidate = pcCandidates.value.get(payload.matchedRom.id ?? -1);
    const expectedVersion = pcExpectedVersion.value;
    if (!candidate || !expectedVersion) {
      matching.value = false;
      return;
    }
    try {
      const selectedMedia =
        pcTarget.value.kind === "component" &&
        pcTarget.value.componentKind === "dlc"
          ? candidate.media.map((media) => media.id)
          : pcTarget.value.kind === "rom"
            ? candidate.media
                .filter(
                  (media) =>
                    media.url === payload.cover?.url_cover ||
                    media.kind === "screenshot",
                )
                .map((media) => media.id)
            : undefined;
      const selection = {
        candidate_id: candidate.id,
        expected_version: expectedVersion,
        query: candidateQuery.value,
        metadata_locale: metadataLocale,
        selected_media_ids: selectedMedia,
      };
      if (pcTarget.value.kind === "component") {
        await romApi.selectPcComponentMetadataCandidate({
          romId: pcTarget.value.romId,
          componentId: pcTarget.value.componentId,
          selection,
        });
      } else {
        await romApi.selectPcMetadataCandidate({
          romId: pcTarget.value.romId,
          selection,
        });
      }
    } catch (error: unknown) {
      if (!matchLanguage.isCurrent(capture)) return;
      const axiosErr = error as { response?: { data?: { detail?: string } } };
      snackbar.error(
        axiosErr.response?.data?.detail ?? t("rom.update-failed"),
        {
          icon: "mdi-close-circle",
        },
      );
      return;
    } finally {
      if (matchLanguage.isCurrent(capture)) matching.value = false;
    }

    if (!matchLanguage.isCurrent(capture)) return;
    snackbar.success(t("rom.rom-updated-successfully"), {
      icon: "mdi-check-bold",
    });
    closeDialog();
    try {
      await refresh?.();
    } catch (refreshError: unknown) {
      console.error("PC match refresh failed", refreshError);
    }
    return;
  }

  const targetRom = rom.value;
  if (!targetRom) {
    matching.value = false;
    return;
  }
  try {
    const data = await submitClassicMatch({
      targetRom,
      matchedRom: payload.matchedRom,
      cover: payload.cover,
      confirmedProviders: payload.confirmedProviders ?? [],
      metadataLocale,
      expectedVersion: consoleExpectedVersion.value,
      isCurrent: () => matchLanguage.isCurrent(capture),
      onScanReplacementRecovered: (recoveredRom, expectedVersion) => {
        rom.value = recoveredRom;
        consoleExpectedVersion.value = expectedVersion;
      },
    });
    if (!data) return;
    if (data.status === "error") throw data.error;
    if (!matchLanguage.isCurrent(capture)) return;
    snackbar.success(matchSuccessMessage(data, t), { icon: "mdi-check-bold" });
    romsStore.update(data.rom as SimpleRom);
    emitter?.emit("intelligenceRomMatched", targetRom.id);
    if (route.name === "rom") romsStore.currentRom = data.rom;
    closeDialog();
  } catch (error: unknown) {
    if (!matchLanguage.isCurrent(capture)) return;
    const axiosErr = error as {
      response?: { status?: number; data?: { detail?: string } };
    };
    const recovery = await recoverProviderMediaConflict(targetRom.id, error);
    if (recovery.status === "recovered") {
      if (!matchLanguage.isCurrent(capture)) return;
      rom.value = recovery.rom;
      consoleExpectedVersion.value = recovery.rom.updated_at;
      showMediaPublicationError(
        axiosErr.response?.data?.detail ?? t("rom.update-failed"),
      );
      return;
    }
    if (recovery.status === "recovery-failed") {
      console.error("Match ROM canonical refresh failed", recovery.error);
    }
    showUpdateError();
  } finally {
    if (matchLanguage.isCurrent(capture)) matching.value = false;
  }
}

function closeDialog() {
  matchLanguage.reset();
  matching.value = false;
  resetMatchFeedback();
  show.value = false;
  searching.value = false;
  searched.value = false;
  providerWarningHeader.value = "";
  searchBy.value = "Name";
}
</script>

<template>
  <ZADialog
    v-model="show"
    icon="mdi-search-web"
    scroll-content
    full-height-on-mobile
    :width="lgAndUp ? 880 : '95vw'"
    height="88vh"
    :persistent="matching"
    @close="closeDialog"
  >
    <template #header>
      <div class="r-v2-match__header">
        <span>{{ t("rom.match-rom") }}</span>
        <!-- The stored filename remains the reliable identity while a manual
             match can replace the display title. -->
        <span
          v-if="rom || pcTarget"
          class="r-v2-match__header-file"
          :title="rom?.fs_name ?? pcTarget?.label"
        >
          {{ rom?.fs_name ?? pcTarget?.label }}
        </span>
      </div>
    </template>

    <template #toolbar>
      <MatchRomToolbar
        :source-filters="sourceFilters"
        :variant="variant"
        :search-text="searchText"
        :search-by="searchBy"
        :searching="searching"
        @toggle-source="toggleSourceFilter"
        @update:variant="variant = $event"
        @update:search-text="searchText = $event"
        @update:search-by="searchBy = $event"
        @search="searchRom"
      />
    </template>

    <template #content>
      <div class="r-v2-match__body">
        <ZAAlert
          v-if="matchError"
          type="error"
          role="alert"
          :text="matchError"
        />
        <MatchRomProviderWarning :provider-header="providerWarningHeader" />
        <component
          :is="variantComponent"
          :rom="rom"
          :results="filteredMatchedRoms"
          :searching="searching"
          :searched="searched"
          @confirm="onBodyConfirm"
        />
        <!-- The body stays covered during persistence because a match may
             update metadata, media, and the canonical response separately. -->
        <div
          v-if="matching"
          class="r-v2-match__saving"
          role="status"
          aria-live="polite"
        >
          <ZASpinner :size="36" />
          <span class="r-v2-match__saving-label">
            {{ t("rom.updating") }}
          </span>
        </div>
      </div>
    </template>

    <template #footer>
      <ZABtn variant="text" :disabled="matching" @click="closeDialog">
        {{ t("common.cancel") }}
      </ZABtn>
      <div class="r-v2-match__footer-spacer" />
      <div v-if="searched && !searching" class="r-v2-match__results">
        <span>{{ t("rom.results-found") }}</span>
        <span class="r-v2-match__results-count">
          {{ filteredMatchedRoms.length }}
        </span>
      </div>
    </template>
  </ZADialog>
</template>
