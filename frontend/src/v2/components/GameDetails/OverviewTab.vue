<script setup lang="ts">
// OverviewTab — single landing surface for everything that doesn't get
// its own tab. Top to bottom:
//   1. Summary paragraph
//   2. Last-played row (TODO: move into a SaveData tab once it lands)
//   3. Quick facts — player count and game modes (game-level
//      characteristics, rendered as semantic values rather than chips)
//   4. RomM Collections — the user's personal collections this ROM
//      lives in, rendered as bookmark-icon chip RouterLinks
//   5. Info grid (Genres / Companies / Franchises / Collections —
//      "Companies" is the API field for merged developer + publisher)
//   6. Screenshots (also reachable via the Media tab's Screenshots subtab,
//      which is where uploads will live)
//   7. HLTB strip
//   8. Related games — a single ZACollapsible collapsing all of:
//      Expansions, DLC, Remakes, Remasters, Similar games.
//
// Status enum + flags (now_playing / backlogged / hidden) and personal
// metrics (rating / difficulty / completion) live in the action ribbon
// — see GameActionBtn (status) and MetricMenuBtn.
import { ZABtn, ZADialog, ZAIcon } from "@v2/lib";
import { getActivePinia } from "pinia";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { IGDBRelatedGame, RomHLTBMetadata } from "@/__generated__";
import HLTBStrip from "@/v2/components/GameDetails/HLTBStrip.vue";
import type { InfoGridSection } from "@/v2/components/GameDetails/InfoGrid.vue";
import LocalizedDescriptionEditor from "@/v2/components/GameDetails/LocalizedDescriptionEditor.vue";
import MetadataCatalogLinkControls from "@/v2/components/GameDetails/MetadataCatalogLinkControls.vue";
import OverviewMediaSurfaces from "@/v2/components/GameDetails/OverviewMediaSurfaces.vue";
import OverviewMetadataGroups from "@/v2/components/GameDetails/OverviewMetadataGroups.vue";
import RelatedGamesGrid from "@/v2/components/GameDetails/RelatedGamesGrid.vue";
import SimilarGamesSection from "@/v2/components/GameDetails/SimilarGamesSection.vue";
import { PROVIDERS, providerId } from "@/v2/components/GameDetails/providers";
import { useCan } from "@/v2/composables/useCan";
import type {
  DescriptionProvider,
  DescriptionResolution,
} from "@/v2/composables/useManualDescription";
import type { ProviderMetadata } from "@/v2/composables/useManualDescription/provenance";
import type { SimilarGameLibraryEntry } from "@/v2/composables/useSimilarGameLibraryResolution";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { resolveRomArtwork } from "@/v2/utils/romArtwork";

defineOptions({ inheritAttrs: false });

const props = withDefaults(
  defineProps<{
    rom: DetailedRom;
    parentRomId: number;
    description: DescriptionResolution;
    descriptionProvider?: DescriptionProvider | null;
    ssMetadata?: ProviderMetadata | null;
    gameModes?: string[];
    sections: InfoGridSection[];
    playerCount: string | null;
    userCollections: import("@/__generated__").UserCollectionSchema[];
    hltb: RomHLTBMetadata | null | undefined;
    lastPlayed: string | null;
    revision: string | null;
    screenshots: string[];
    expansions: IGDBRelatedGame[];
    dlcs: IGDBRelatedGame[];
    localDlcCandidates: Array<{
      igdbId: number;
      componentId: number;
      name: string;
      coverUrl: string;
    }>;
    localExpansionCandidates: Array<{
      igdbId: number;
      componentId: number;
      name: string;
      coverUrl: string;
    }>;
    remakes: IGDBRelatedGame[];
    remasters: IGDBRelatedGame[];
    similarGames: SimilarGameLibraryEntry[];
    refreshRom?: () => Promise<boolean>;
  }>(),
  {
    refreshRom: async () => true,
  },
);

const emit = defineEmits<{ refresh: [] }>();

const editPermission = getActivePinia()
  ? useCan("rom.edit", {
      kind: "rom",
      get id() {
        return props.rom.id;
      },
    })
  : null;
const canEdit = computed(() => editPermission?.value ?? false);
const descriptionEditorOpen = ref(false);

async function refreshDescription() {
  await props.refreshRom();
  descriptionEditorOpen.value = false;
}

// Mirror HLTBStrip's "has anything to show" so the section heading only
// appears alongside the strip (which renders nothing without durations).
const hasHltb = computed(() => {
  const m = props.hltb;
  if (!m) return false;
  return [m.main_story, m.main_plus_extra, m.completionist, m.all_styles].some(
    (v) => (v ?? 0) > 0,
  );
});

const { t, locale } = useI18n();
watch(
  () => props.rom.id,
  () => {
    descriptionEditorOpen.value = false;
  },
);

// Videos surface on the overview (the rest of the art lives in the Media tab's
// Artwork subtab). Same resolver, filtered to videos: scraped clips plus any
// video files in the game folder.
const videos = computed(() =>
  resolveRomArtwork(props.rom).filter((a) => a.isVideo),
);

// Related — show the panel only if at least one section has items.
const hasRelated = computed(
  () =>
    props.expansions.length +
      props.dlcs.length +
      props.localExpansionCandidates.length +
      props.localDlcCandidates.length +
      props.remakes.length +
      props.remasters.length +
      props.similarGames.length >
    0,
);

// Attribution — credit the metadata providers that supplied data for this
// ROM (mirrors v1's GameInfo footer). Reuses the PROVIDERS registry so the
// list stays in sync with the Metadata tab; providers without a public URL
// render as plain text.
const dataProviders = computed(() =>
  PROVIDERS.map((p) => {
    const id = providerId(props.rom, p);
    if (id === null) return null;
    return { name: p.name, href: p.url ? p.url(id, props.rom) : null };
  }).filter((e): e is { name: string; href: string | null } => e !== null),
);

// Cover art is credited from the cover URL's host (covers can come from
// sources that aren't in PROVIDERS, e.g. SteamGridDB / Libretro).
const COVER_HOSTS: Record<string, string> = {
  "images.igdb.com": "IGDB",
  "screenscraper.fr": "ScreenScraper",
  "neoclone.screenscraper.fr": "ScreenScraper",
  "cdn.mobygames.com": "MobyGames",
  "cdn2.mobygames.com": "MobyGames",
  "retroachievements.org": "RetroAchievements",
  "media.retroachievements.org": "RetroAchievements",
  "images.launchbox-app.com": "LaunchBox",
  "cdn.steamgriddb.com": "SteamGridDB",
  "cdn2.steamgriddb.com": "SteamGridDB",
  "hasheous.org": "Hasheous",
  "infinity.unstable.life": "Flashpoint",
  "howlongtobeat.com": "HowLongToBeat",
  "thumbnails.libretro.com": "Libretro",
};

const coverSource = computed(() => {
  if (!props.rom.url_cover) return null;
  try {
    return COVER_HOSTS[new URL(props.rom.url_cover).hostname] ?? null;
  } catch {
    return null;
  }
});

const youtubeVideoId = computed(() => {
  const source = props.rom as DetailedRom & {
    youtube_video_id?: string | null;
  };
  return (
    props.rom.manual_metadata?.youtube_video_id ??
    source.youtube_video_id ??
    null
  );
});
</script>

<template>
  <section class="overview-tab">
    <!-- 1. Summary -->
    <div class="overview-tab__summary-row d-flex align-start ga-2">
      <div class="flex-grow-1 overview-tab__description">
        <p
          v-if="description.text"
          class="overview-tab__summary"
          :lang="description.resolvedLocale ?? undefined"
        >
          {{ description.text }}
        </p>
        <span
          v-if="description.source === 'catalog'"
          data-testid="catalog-description-provenance"
        >
          {{ t("settings.metadata-catalogs") }} ·
          {{ description.resolvedLocale }} ·
          {{ rom.catalog_resolution?.description.catalog_revision }}
        </span>
      </div>
      <ZABtn
        v-if="canEdit"
        data-testid="overview-description-edit"
        size="large"
        icon="mdi-pencil-outline"
        :aria-label="t('common.edit')"
        variant="text"
        @click="descriptionEditorOpen = true"
      />
    </div>
    <ZADialog v-model="descriptionEditorOpen" scroll-content>
      <template #header>{{ t("rom.description-editor") }}</template>
      <template #content>
        <LocalizedDescriptionEditor
          :rom-id="rom.id"
          :expected-version="rom.updated_at"
          :manual-metadata="rom.manual_metadata"
          :steam-metadata="rom.steam_metadata"
          :ss-metadata="ssMetadata"
          :igdb-summary="rom.igdb_id ? rom.summary : null"
          :catalog-description="rom.catalog_resolution?.description"
          :catalog-descriptions="rom.catalog_resolution?.localized_descriptions"
          :provider="descriptionProvider ?? null"
          @saved="refreshDescription"
        />
      </template>
    </ZADialog>

    <MetadataCatalogLinkControls
      :rom-id="rom.id"
      :link="rom.catalog_link"
      @changed="props.refreshRom"
    />

    <OverviewMetadataGroups
      :rom="rom"
      :sections="sections"
      :revision="revision"
      :last-played="lastPlayed"
      :player-count="playerCount"
      :game-modes="gameModes"
      :user-collections="userCollections"
    />

    <OverviewMediaSurfaces
      :screenshots="screenshots"
      :videos="videos"
      :youtube-video-id="youtubeVideoId"
    />

    <!-- 5. HLTB -->
    <div v-if="hasHltb" class="overview-tab__section">
      <h4 class="overview-tab__section-heading">
        <ZAIcon icon="mdi-clock-outline" size="14" />
        {{ t("rom.how-long-to-beat") }}
      </h4>
      <HLTBStrip :metadata="hltb" />
    </div>

    <!-- 5. Related games — each category gets its own labelled section,
         rendered inline as siblings to the rest of the overview blocks.
         No collapsible wrapper: these sections aren't a distinct
         "surface" the user needs to expand into; they're just more
         metadata, and the empty sections are already hidden by their
         own `v-if`. -->
    <template v-if="hasRelated">
      <div
        v-if="expansions.length || localExpansionCandidates.length"
        class="overview-tab__section"
      >
        <h4 class="overview-tab__section-heading">
          <ZAIcon icon="mdi-puzzle-outline" size="14" />
          Expansions
        </h4>
        <RelatedGamesGrid
          title=""
          :items="expansions"
          is-dlc
          :parent-rom-id="parentRomId"
          :local-candidates="localExpansionCandidates"
        />
      </div>
      <div
        v-if="dlcs.length || localDlcCandidates.length"
        class="overview-tab__section"
      >
        <h4 class="overview-tab__section-heading">
          <ZAIcon icon="mdi-package-variant-closed" size="14" />
          DLC
        </h4>
        <RelatedGamesGrid
          title=""
          :items="dlcs"
          is-dlc
          :parent-rom-id="parentRomId"
          :local-candidates="localDlcCandidates"
        />
      </div>
      <div v-if="remakes.length" class="overview-tab__section">
        <h4 class="overview-tab__section-heading">
          <ZAIcon icon="mdi-refresh" size="14" />
          Remakes
        </h4>
        <RelatedGamesGrid title="" :items="remakes" />
      </div>
      <div v-if="remasters.length" class="overview-tab__section">
        <h4 class="overview-tab__section-heading">
          <ZAIcon icon="mdi-image-auto-adjust" size="14" />
          Remasters
        </h4>
        <RelatedGamesGrid title="" :items="remasters" />
      </div>
      <SimilarGamesSection :items="similarGames" />
    </template>

    <!-- 6. Attribution — credit the metadata + cover-art sources -->
    <div
      v-if="dataProviders.length || coverSource"
      class="overview-tab__attribution"
    >
      <i18n-t
        v-if="dataProviders.length"
        keypath="rom.data-provided-by"
        tag="div"
      >
        <template #sources>
          <template v-for="(source, index) in dataProviders" :key="source.name"
            ><span v-if="index > 0">{{
              index === dataProviders.length - 1 ? ` ${t("common.and")} ` : ", "
            }}</span
            ><a
              v-if="source.href"
              class="overview-tab__attribution-link"
              :href="source.href"
              target="_blank"
              rel="noopener"
              >{{ source.name }}</a
            ><span v-else>{{ source.name }}</span></template
          >
        </template>
      </i18n-t>
      <i18n-t v-if="coverSource" keypath="rom.cover-art-provided-by" tag="div">
        <template #source>
          <span>{{ coverSource }}</span>
        </template>
      </i18n-t>
    </div>
  </section>
</template>

<style scoped>
.overview-tab {
  display: flex;
  flex-direction: column;
  gap: 30px;
}

.overview-tab__description {
  min-width: 0;
  overflow-wrap: anywhere;
}

.overview-tab__summary {
  white-space: pre-line;
  font-size: 13.5px;
  line-height: 1.7;
  color: var(--r-color-fg-secondary);
  margin: 0;
}
.overview-tab__summary--muted {
  font-style: italic;
  color: var(--r-color-fg-muted);
}

/* Labelled overview section (screenshots, HLTB, each related-games
   category) — a heading + its content as a sibling block in the overview
   flex column; the outer column's `gap: 30px` provides separation. */
.overview-tab__section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.overview-tab__section-heading {
  margin: 0;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  font-weight: var(--r-font-weight-bold);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--r-color-fg-faint);
}

/* Attribution — a quiet, italic credits footer for the metadata and
   cover-art sources. */
.overview-tab__attribution {
  display: flex;
  flex-direction: column;
  gap: 2px;
  font-size: 11.5px;
  font-style: italic;
  line-height: 1.6;
  color: var(--r-color-fg-faint);
}
.overview-tab__attribution-link {
  color: inherit;
  text-decoration: underline;
  text-decoration-color: var(--r-color-border-strong);
  text-underline-offset: 2px;
  transition: color var(--r-motion-fast) var(--r-motion-ease-out);
}
.overview-tab__attribution-link:hover {
  color: var(--r-color-fg-secondary);
}
</style>
