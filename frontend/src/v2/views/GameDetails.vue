<script setup lang="ts">
import type { ZATabNavItem } from "@v2/lib";
import { storeToRefs } from "pinia";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { onBeforeRouteUpdate, useRoute, useRouter } from "vue-router";
import { ROUTES } from "@/plugins/router";
import AchievementsTab from "@/v2/components/GameDetails/AchievementsTab.vue";
import CoverColumn from "@/v2/components/GameDetails/CoverColumn.vue";
import FilesTab from "@/v2/components/GameDetails/FilesTab/FilesTab.vue";
import GameDetailSupportColumn from "@/v2/components/GameDetails/GameDetailSupportColumn.vue";
import GameDetailTabRow from "@/v2/components/GameDetails/GameDetailTabRow.vue";
import GameHeroHead from "@/v2/components/GameDetails/GameHeroHead.vue";
import MediaTab from "@/v2/components/GameDetails/MediaTab.vue";
import MetadataTab from "@/v2/components/GameDetails/MetadataTab.vue";
import NotesTab from "@/v2/components/GameDetails/NotesTab.vue";
import OverviewTab from "@/v2/components/GameDetails/OverviewTab.vue";
import PatcherTab from "@/v2/components/GameDetails/PatcherTab.vue";
import PcComponents from "@/v2/components/GameDetails/PcComponents.vue";
import SaveDataTab from "@/v2/components/GameDetails/SaveDataTab.vue";
import { useGameDetailsBackground } from "@/v2/components/GameDetails/useGameDetailsBackground";
import { useGameDetailsOverviewData } from "@/v2/composables/useGameDetailsOverviewData";
import { useGameDownloadDetails } from "@/v2/composables/useGameDownloadDetails";
import { usePageTitle } from "@/v2/composables/usePageTitle";
import { useReducedMotion } from "@/v2/composables/useReducedMotion";
import { useRightStickScroll } from "@/v2/composables/useRightStickScroll";
import { useWebpSupport } from "@/v2/composables/useWebpSupport";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import storeAuth from "@/v2/data/adapters/legacy/stores/auth";
import storeRoms from "@/v2/data/adapters/legacy/stores/roms";
import { isPcPlatform } from "@/v2/utils/isPcPlatform";
import { isRomVerified } from "@/v2/utils/romVerification";

const route = useRoute();
const router = useRouter();
const romsStore = storeRoms();
const authStore = storeAuth();
const { currentRom } = storeToRefs(romsStore);
const { toWebp } = useWebpSupport();
const { locale, t } = useI18n();

const { enabled: reducedMotion } = useReducedMotion();

// Param-change navigation guard — the route's `beforeEnter` in
// `plugins/router.ts` only fires on initial entry; navigating between
// `/rom/123` and `/rom/456` reuses this component, so currentRom
// would stay stale (e.g. clicking an "Owned" related game card
// wouldn't refresh the view). Mirror the beforeEnter logic here for
// param updates, then scroll the document viewport back to the top so the new
// ROM's overview doesn't start halfway down where the user clicked.
const pdfDocumentActive = ref(false);
const heroVisible = ref(false);
const heroLogoVisible = ref(false);
const lowerElement = ref<HTMLElement | null>(null);

// Right stick moves the document viewport for detail tabs. An active PDF
// keeps its independent scroll owner through usePdfDocumentControls.
useRightStickScroll(
  () => window,
  () => !pdfDocumentActive.value,
);

onBeforeRouteUpdate(async (to) => {
  pdfDocumentActive.value = false;
  const nextId = parseInt(to.params.rom as string);
  if (Number.isNaN(nextId)) return;
  const sameRom = romsStore.currentRom?.id === nextId;
  if (!sameRom) {
    try {
      const { data } = await romApi.getRom({
        romId: nextId,
        metadataLocale: locale.value,
      });
      romsStore.setCurrentRom(data);
    } catch (error) {
      console.error(error);
    }
  }
  // Reset the document viewport on every navigation (even if the
  // currentRom hasn't changed — e.g. re-entering the same ROM from
  // its own page): the document is the sole non-PDF scroll context here.
  window.scrollTo({ top: 0, behavior: "smooth" });
});
// Active tab — URL-persistent via `?tab=`.
const tab = ref<string>((route.query.tab as string) || "overview");
watch(locale, async () => {
  if (!currentRom.value) return;
  try {
    const { data } = await romApi.getRom({
      romId: currentRom.value.id,
      metadataLocale: locale.value,
    });
    romsStore.setCurrentRom(data);
  } catch (error) {
    console.error(error);
  }
});
watch(tab, (value) => {
  if (value !== "media") pdfDocumentActive.value = false;
  if (route.query.tab !== value) {
    router.replace({
      path: route.path,
      query: { ...route.query, tab: value },
    });
  }
});

onBeforeUnmount(() => {
  pdfDocumentActive.value = false;
});
watch(
  () => route.query.tab,
  (value) => {
    if (typeof value === "string" && value !== tab.value) {
      tab.value = value;
    }
  },
);

const title = computed(() => {
  const r = currentRom.value;
  if (!r) return "";
  return r.name || r.fs_name_no_ext;
});

usePageTitle(() => title.value);

const platformLabel = computed(() => {
  const r = currentRom.value;
  if (!r) return "";
  return r.platform_custom_name || r.platform_display_name;
});

const regions = computed(() => currentRom.value?.regions ?? []);
const languages = computed(() => currentRom.value?.languages ?? []);
const tags = computed(() => currentRom.value?.tags ?? []);

const verified = computed(() =>
  currentRom.value ? isRomVerified(currentRom.value) : false,
);

const coverPath = computed(() => {
  const r = currentRom.value;
  if (!r) return null;
  const path = r.path_cover_large ?? r.path_cover_small ?? null;
  return path ? toWebp(path) : null;
});

const coverFallback = computed(() => currentRom.value?.url_cover ?? null);
const resolvedCover = computed(() => coverPath.value ?? coverFallback.value);
const activeOwnedCoverSrc = computed(() => {
  const rom = currentRom.value;
  if (!rom) return null;
  const candidate = rom.owned_media?.find(
    (item) =>
      item.id === rom.active_owned_cover_media_id &&
      item.role === "cover" &&
      item.owned_path,
  );
  return candidate ? `/api/roms/${rom.id}/media/${candidate.id}/content` : null;
});
const isActiveDetailsRoute = computed(() => route.name === ROUTES.ROM);
useGameDetailsBackground({
  currentRom,
  fallback: resolvedCover,
  isActiveDetailsRoute,
  reducedMotion,
  heroVisible: computed(() => heroVisible.value),
  lowerElement,
});

const raMetadata = computed(() => currentRom.value?.merged_ra_metadata ?? null);
const achievementsTotal = computed(
  () => raMetadata.value?.achievements?.length ?? 0,
);

// User's earned-achievements for this ROM. Same shape as v1: locate the
// matching `RAUserGameProgression` in the auth user's bundle by
// `rom_ra_id`, then index its `earned_achievements` by `id`
// (== achievement.badge_id) so the tab can do O(1) per-row lookups.
const earnedAchievementIds = computed<ReadonlySet<string>>(() => {
  const romRaId = currentRom.value?.ra_id;
  if (!romRaId) return new Set<string>();
  const progression = authStore.user?.ra_progression?.results?.find(
    (r) => r.rom_ra_id === romRaId,
  );
  return new Set((progression?.earned_achievements ?? []).map((e) => e.id));
});
const achievementsEarned = computed(() => earnedAchievementIds.value.size);

const savesCount = computed(() => currentRom.value?.user_saves?.length ?? 0);
const statesCount = computed(() => currentRom.value?.user_states?.length ?? 0);
const saveDataCount = computed(() => savesCount.value + statesCount.value);

const filesCount = computed(() => currentRom.value?.files?.length ?? 0);
const isPcRom = computed(
  () => currentRom.value != null && isPcPlatform(currentRom.value),
);
const {
  dlcs,
  expansions,
  gameModes,
  lastPlayed,
  localDlcCandidates,
  localExpansionCandidates,
  overviewDescription,
  overviewSections,
  playerCount,
  remakes,
  remasters,
  selectedOverviewScreenshots,
  userCollections,
  visibleSimilarGames,
} = useGameDetailsOverviewData({
  currentRom,
  locale,
  t,
  isPcRom,
  routeRom: computed(() => route.params.rom),
});
const {
  archiveSets,
  archiveSetsState,
  folderDownload,
  hasGameDownload,
  preparedSelection,
} = useGameDownloadDetails(currentRom);

async function refreshPcDetails(): Promise<boolean> {
  if (!currentRom.value) return false;
  try {
    const { data } = await romApi.getRom({
      romId: currentRom.value.id,
      metadataLocale: locale.value,
    });
    romsStore.setCurrentRom(data);
    return true;
  } catch (error) {
    console.error(error);
    return false;
  }
}

async function refreshDownloadDetails(): Promise<void> {
  await refreshPcDetails();
}

// A manifest-backed component set or a server-published folder capability owns
// the Game Download surface. A preparable source still uses the existing
// manifest action, while console ROMs without either retain their patch flow.
const tabs = computed<ZATabNavItem[]>(() => [
  { id: "overview", label: t("rom.tab-overview") },
  ...(hasGameDownload.value
    ? [{ id: "pc-components", label: t("rom.game-downloads") }]
    : []),
  ...(!isPcRom.value ? [{ id: "patcher", label: t("common.patcher") }] : []),
  { id: "media", label: t("rom.media") },
  { id: "files", label: t("rom.tab-files"), badge: filesCount.value },
  { id: "notes", label: t("rom.tab-notes") },
  {
    id: "achievements",
    label: t("rom.tab-achievements"),
    badge: `${achievementsEarned.value}/${achievementsTotal.value}`,
  },
  {
    id: "save-data",
    label: t("rom.save-data"),
    badge: saveDataCount.value,
  },
  { id: "metadata", label: t("rom.metadata") },
]);
</script>

<template>
  <section
    v-if="currentRom"
    class="r-v2-det"
    :class="{
      'r-v2-det--with-hero': heroVisible,
      'r-v2-det--with-hero-logo': heroLogoVisible,
    }"
  >
    <div class="r-v2-det__body">
      <div class="r-v2-det__hero-stage">
        <GameHeroHead
          :rom="currentRom"
          :title="title"
          :platform-label="platformLabel"
          :verified="verified"
          :regions="regions"
          :languages="languages"
          :tags="tags"
          @hero-visibility-change="heroVisible = $event"
          @hero-logo-visibility-change="heroLogoVisible = $event"
        >
          <template #cover="{ logoSrc, onLogoError }">
            <CoverColumn
              :rom="currentRom"
              :alt="title"
              :cover-src="activeOwnedCoverSrc"
              :logo-src="logoSrc"
              @logo-error="onLogoError"
            />
          </template>
        </GameHeroHead>
      </div>
      <div ref="lowerElement" class="r-v2-det__lower">
        <div class="r-v2-det__lower-content">
          <GameDetailSupportColumn
            :rom="currentRom"
            :hltb="currentRom.hltb_metadata"
            :similar-games="visibleSimilarGames"
          />

          <div class="r-v2-det__right-column">
            <GameDetailTabRow
              v-model="tab"
              :items="tabs"
              :rom-id="currentRom.id"
              :platform-id="currentRom.platform_id"
            />

            <div class="r-v2-det__panel">
              <OverviewTab
                v-if="tab === 'overview'"
                :rom="currentRom"
                :parent-rom-id="currentRom.id"
                :description="overviewDescription"
                :description-provider="isPcRom ? 'steam' : 'screenscraper'"
                :game-modes="gameModes"
                :sections="overviewSections"
                :ss-metadata="currentRom.ss_metadata"
                :player-count="playerCount"
                :user-collections="userCollections"
                :hltb="currentRom.hltb_metadata"
                :last-played="lastPlayed"
                :revision="currentRom.revision ?? null"
                :screenshots="selectedOverviewScreenshots"
                :expansions="expansions"
                :dlcs="dlcs"
                :local-dlc-candidates="localDlcCandidates"
                :local-expansion-candidates="localExpansionCandidates"
                :remakes="remakes"
                :remasters="remasters"
                :similar-games="visibleSimilarGames"
                :refresh-rom="refreshPcDetails"
                @refresh="refreshPcDetails"
              />
              <FilesTab
                v-if="tab === 'files'"
                :rom="currentRom"
                :refresh="refreshPcDetails"
              />
              <template v-if="tab === 'pc-components' && hasGameDownload">
                <PcComponents
                  :rom-id="currentRom.id"
                  :components="currentRom.components ?? []"
                  :folder-download="folderDownload"
                  :prepared-selection="preparedSelection"
                  :archive-sets="archiveSets"
                  :archive-sets-state="archiveSetsState"
                  :refresh="refreshDownloadDetails"
                  :parent-name="currentRom.name ?? currentRom.fs_name_no_tags"
                  :platform-name="currentRom.platform_display_name"
                  :rom-file-name="currentRom.fs_name"
                />
              </template>
              <PatcherTab
                v-if="tab === 'patcher' && !isPcRom"
                :rom="currentRom"
              />
              <MediaTab
                v-if="tab === 'media'"
                :rom="currentRom"
                :refresh="refreshPcDetails"
                @pdf-document-focus-change="pdfDocumentActive = $event"
              />
              <NotesTab v-if="tab === 'notes'" :rom="currentRom" />
              <AchievementsTab
                v-if="tab === 'achievements'"
                :metadata="raMetadata"
                :earned-achievement-ids="earnedAchievementIds"
              />
              <SaveDataTab v-if="tab === 'save-data'" :rom="currentRom" />
              <MetadataTab v-if="tab === 'metadata'" :rom="currentRom" />
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>

  <section v-else class="r-v2-det__empty">
    <p>{{ t("rom.loading-rom") }}</p>
  </section>
</template>
<style scoped src="./gameDetails.css" />
