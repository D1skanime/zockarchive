<script setup lang="ts">
import type { ZATabNavItem } from "@v2/lib";
import { storeToRefs } from "pinia";
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  watch,
} from "vue";
import { useI18n } from "vue-i18n";
import { onBeforeRouteUpdate, useRoute, useRouter } from "vue-router";
import { ROUTES } from "@/plugins/router";
import AchievementsTab from "@/v2/components/GameDetails/AchievementsTab.vue";
import CoverColumn from "@/v2/components/GameDetails/CoverColumn.vue";
import FilesTab from "@/v2/components/GameDetails/FilesTab/FilesTab.vue";
import GameDetailSupportColumn from "@/v2/components/GameDetails/GameDetailSupportColumn.vue";
import GameDetailTabRow from "@/v2/components/GameDetails/GameDetailTabRow.vue";
import GameHeroHead from "@/v2/components/GameDetails/GameHeroHead.vue";
import type { InfoGridSection } from "@/v2/components/GameDetails/InfoGrid.vue";
import MediaTab from "@/v2/components/GameDetails/MediaTab.vue";
import MetadataTab from "@/v2/components/GameDetails/MetadataTab.vue";
import NotesTab from "@/v2/components/GameDetails/NotesTab.vue";
import OverviewTab from "@/v2/components/GameDetails/OverviewTab.vue";
import PatcherTab from "@/v2/components/GameDetails/PatcherTab.vue";
import PcComponents from "@/v2/components/GameDetails/PcComponents.vue";
import SaveDataTab from "@/v2/components/GameDetails/SaveDataTab.vue";
import { useGameDetailsBackground } from "@/v2/components/GameDetails/useGameDetailsBackground";
import { useGameDownloadDetails } from "@/v2/composables/useGameDownloadDetails";
import { useLocalDlcOverviewCandidates } from "@/v2/composables/useLocalDlcOverviewCandidates";
import { resolveDescription } from "@/v2/composables/useManualDescription";
import { usePageTitle } from "@/v2/composables/usePageTitle";
import { useReducedMotion } from "@/v2/composables/useReducedMotion";
import { useRightStickScroll } from "@/v2/composables/useRightStickScroll";
import { useVisibleSimilarGames } from "@/v2/composables/useVisibleSimilarGames";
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
const lowerElement = ref<HTMLElement | null>(null);
const pdfDocumentActive = ref(false);
const heroVisible = ref(false);
const coverBottom = ref<number | null>(null);
const supportClearance = ref(0);
let lowerObserver: ResizeObserver | null = null;

function updateSupportClearance() {
  const lower = lowerElement.value;
  if (!lower || coverBottom.value === null) {
    supportClearance.value = 0;
    return;
  }
  supportClearance.value = Math.max(
    0,
    coverBottom.value - lower.getBoundingClientRect().top,
  );
}

function updateCoverProjection(nextCoverBottom: number) {
  coverBottom.value = nextCoverBottom;
  void nextTick(updateSupportClearance);
}

const supportProjectionStyle = computed(() => ({
  "--r-det-support-cover-clearance": `${supportClearance.value}px`,
}));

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
      const { data } = await romApi.getRom({ romId: nextId });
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
  lowerObserver?.disconnect();
  lowerObserver = null;
});
onMounted(() => {
  lowerObserver = new ResizeObserver(() => updateSupportClearance());
  if (lowerElement.value) lowerObserver.observe(lowerElement.value);
  window.addEventListener("resize", updateSupportClearance);
});
onBeforeUnmount(() => {
  window.removeEventListener("resize", updateSupportClearance);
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

const overviewDescription = computed(() => {
  const rom = currentRom.value;
  return resolveDescription({
    manualMetadata: rom?.manual_metadata,
    steamMetadata: rom?.steam_metadata,
    ssMetadata: rom?.ss_metadata,
    igdbSummary: rom?.igdb_id ? rom.summary : null,
    locale: locale.value,
    provider: !rom ? null : isPcRom.value ? "steam" : "screenscraper",
  });
});

usePageTitle(() => title.value);

const platformLabel = computed(() => {
  const r = currentRom.value;
  if (!r) return "";
  return r.platform_custom_name || r.platform_display_name;
});

const genres = computed(() => currentRom.value?.metadatum?.genre_options ?? []);
const themes = computed(() => currentRom.value?.metadatum?.theme_options ?? []);
const franchises = computed(
  () => currentRom.value?.metadatum?.franchises ?? [],
);
const companyRoles = computed(
  () => currentRom.value?.metadatum?.company_roles ?? [],
);
const roleItems = (role: string) =>
  companyRoles.value
    .filter((company) => company.roles?.includes(role))
    .map((company) => ({
      id: company.id === null ? undefined : `igdb:${company.id}`,
      label: company.name,
    }));
const collections = computed(
  () => currentRom.value?.metadatum?.collections ?? [],
);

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
const selectedOverviewScreenshots = computed(() => {
  const rom = currentRom.value;
  if (!rom) return [];
  const mediaById = new Map(
    (rom.owned_media ?? []).map((item) => [item.id, item]),
  );
  return (rom.owned_media_placements ?? [])
    .filter((placement) => placement.surface === "overview")
    .toSorted((a, b) => a.position - b.position)
    .flatMap((placement) => {
      const media = mediaById.get(placement.media_id);
      return media?.role === "screenshot" && media.owned_path
        ? [`/api/roms/${rom.id}/media/${media.id}/content`]
        : [];
    });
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

const lastPlayed = computed(() => {
  const ts = currentRom.value?.rom_user?.last_played;
  if (!ts) return null;
  return new Date(ts).toLocaleString();
});

const overviewSections = computed<InfoGridSection[]>(() => [
  { label: t("rom.genres"), items: genres.value, filter: "genres" },
  { label: t("rom.themes"), items: themes.value, filter: "themes" },
  { label: t("rom.main-developer"), items: roleItems("developer") },
  { label: t("rom.publishers"), items: roleItems("publisher") },
  {
    label: t("rom.companies"),
    items: roleItems("porting").concat(roleItems("supporting")),
  },
  {
    label: t("rom.franchises"),
    items: franchises.value.map((label) => ({ label })),
    filter: "franchises",
  },
  {
    label: t("rom.collections"),
    items: collections.value.map((label) => ({ label })),
    filter: "collections",
  },
]);

const playerCount = computed<string | null>(() => {
  const pc = currentRom.value?.metadatum?.player_count;
  return pc ? pc.trim() : null;
});
const userCollections = computed(
  () => currentRom.value?.user_collections ?? [],
);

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

const igdb = computed(() => currentRom.value?.igdb_metadata ?? null);
const { visibleGames: visibleSimilarGames } = useVisibleSimilarGames({
  currentRom,
  routeRom: computed(() => route.params.rom),
});
const remakes = computed(() => igdb.value?.remakes ?? []);
const remasters = computed(() => igdb.value?.remasters ?? []);
const expansions = computed(() => igdb.value?.expansions ?? []);
const dlcs = computed(() => igdb.value?.dlcs ?? []);
const { localDlcCandidates, localExpansionCandidates } =
  useLocalDlcOverviewCandidates(currentRom);

const savesCount = computed(() => currentRom.value?.user_saves?.length ?? 0);
const statesCount = computed(() => currentRom.value?.user_states?.length ?? 0);
const saveDataCount = computed(() => savesCount.value + statesCount.value);

const filesCount = computed(() => currentRom.value?.files?.length ?? 0);
const isPcRom = computed(
  () => currentRom.value != null && isPcPlatform(currentRom.value),
);
const { archiveSets, archiveSetsState, folderDownload, hasGameDownload } =
  useGameDownloadDetails(currentRom);

async function refreshPcDetails(): Promise<boolean> {
  if (!currentRom.value) return false;
  try {
    const { data } = await romApi.getRom({ romId: currentRom.value.id });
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
    :class="{ 'r-v2-det--with-hero': heroVisible }"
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
          @cover-projection-change="updateCoverProjection"
        >
          <template #cover="{ logoSrc, onLogoError, onProjectionChange }">
            <CoverColumn
              :rom="currentRom"
              :alt="title"
              :cover-src="activeOwnedCoverSrc"
              :logo-src="logoSrc"
              @logo-error="onLogoError"
              @projection-change="onProjectionChange"
            />
          </template>
        </GameHeroHead>
      </div>
      <div ref="lowerElement" class="r-v2-det__lower">
        <div class="r-v2-det__lower-content">
          <GameDetailSupportColumn
            :style="supportProjectionStyle"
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
                @refresh="refreshPcDetails"
              />
              <FilesTab v-if="tab === 'files'" :rom="currentRom" />
              <template v-if="tab === 'pc-components' && hasGameDownload">
                <PcComponents
                  :rom-id="currentRom.id"
                  :components="currentRom.components ?? []"
                  :folder-download="folderDownload"
                  :archive-sets="archiveSets"
                  :archive-sets-state="archiveSetsState"
                  :refresh="refreshDownloadDetails"
                  :parent-name="currentRom.name ?? currentRom.fs_name_no_tags"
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
