<script setup lang="ts">
// Shared media navigation keeps source catalogs and active placements separate.
// The parent supplies canonical owner data after each mutation.
import { ZATabNav, type ZATabNavItem } from "@v2/lib";
import {
  computed,
  defineAsyncComponent,
  onBeforeUnmount,
  ref,
  watch,
} from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import ActiveRomMediaPlacements from "@/v2/components/GameDetails/ActiveRomMediaPlacements.vue";
import PcCoverMediaTab from "@/v2/components/GameDetails/PcCoverMediaTab.vue";
import PcLocalMediaReview from "@/v2/components/GameDetails/PcLocalMediaReview.vue";
import type { PcCoverMediaTarget } from "@/v2/components/GameDetails/pcCoverMediaTarget";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { isPcPlatform } from "@/v2/utils/isPcPlatform";

const ManualSubtab = defineAsyncComponent(
  () => import("@/v2/components/GameDetails/ManualSubtab.vue"),
);
const SoundtrackPanel = defineAsyncComponent(
  () => import("@/v2/components/GameDetails/SoundtrackPanel.vue"),
);
const ScreenshotsSubtab = defineAsyncComponent(
  () => import("@/v2/components/GameDetails/ScreenshotsSubtab.vue"),
);
const ArtworkSubtab = defineAsyncComponent(
  () => import("@/v2/components/GameDetails/ArtworkSubtab.vue"),
);
const LogoSubtab = defineAsyncComponent(
  () => import("@/v2/components/GameDetails/LogoSubtab.vue"),
);
const HeroSubtab = defineAsyncComponent(
  () => import("@/v2/components/GameDetails/HeroSubtab.vue"),
);

const props = defineProps<{
  rom: DetailedRom;
  refresh: () => Promise<boolean>;
}>();
const emit = defineEmits<{
  "pdf-document-focus-change": [active: boolean];
}>();
const { t } = useI18n();
const isPcRom = computed(() => isPcPlatform(props.rom));
const ownedMediaProviders = computed(() =>
  [
    ...new Set(
      (props.rom.owned_media ?? [])
        .filter(
          (media) =>
            media.state === "active" &&
            media.origin === "provider" &&
            Boolean(media.provider),
        )
        .map((media) => media.provider as string),
    ),
  ].sort(),
);

// ---------- Subtab state ----------
// Mirrored to `?subtab=` so the SoundtrackMiniPlayer can detect when the full
// player is visible here and hide itself to avoid duplication.
const validSubtabs = [
  "cover",
  "manual",
  "screenshots",
  "artwork",
  "heroes",
  "logos",
  "backgrounds",
  "overview-images",
  "soundtrack",
] as const;
type Subtab = (typeof validSubtabs)[number];

const route = useRoute();
const router = useRouter();

const subTab = ref<Subtab>(
  validSubtabs.includes(route.query.subtab as Subtab)
    ? (route.query.subtab as Subtab)
    : "screenshots",
);

watch(subTab, (value) => {
  if (route.query.subtab !== value) {
    router.replace({
      path: route.path,
      query: { ...route.query, subtab: value },
    });
  }
});

watch(
  () => route.query.subtab,
  (value) => {
    if (typeof value === "string" && validSubtabs.includes(value as Subtab)) {
      subTab.value = value as Subtab;
    }
  },
);

// When the user navigates away from the Media tab, drop the subtab query
// param so stale state doesn't leak onto other tabs.
watch(
  () => route.query.tab,
  (value) => {
    if (value !== "media") emit("pdf-document-focus-change", false);
    if (value !== "media" && route.query.subtab) {
      const rest = { ...route.query };
      delete rest.subtab;
      router.replace({ path: route.path, query: rest });
    }
  },
);

watch(subTab, (value) => {
  if (value !== "manual") emit("pdf-document-focus-change", false);
});

onBeforeUnmount(() => emit("pdf-document-focus-change", false));

// ---------- Shared subtab navigation ----------
const subtabDefs = computed<ZATabNavItem[]>(() => [
  {
    id: "cover",
    label: t("rom.pc-media-role-cover"),
    icon: "mdi-image-check-outline",
    controls: "media-panel-cover",
    tabId: "media-tab-cover",
  },
  {
    id: "manual",
    label: t("rom.manual"),
    icon: "mdi-book-open-page-variant-outline",
    controls: "media-panel-manual",
    tabId: "media-tab-manual",
  },
  {
    id: "screenshots",
    label: t("rom.screenshots"),
    icon: "mdi-image-multiple-outline",
    controls: "media-panel-screenshots",
    tabId: "media-tab-screenshots",
  },
  {
    id: "artwork",
    label: t("rom.artwork"),
    icon: "mdi-palette-outline",
    controls: "media-panel-artwork",
    tabId: "media-tab-artwork",
  },
  {
    id: "heroes",
    label: t("rom.heroes"),
    icon: "mdi-panorama-variant-outline",
    controls: "media-panel-heroes",
    tabId: "media-tab-heroes",
  },
  {
    id: "logos",
    label: t("rom.logos"),
    icon: "mdi-format-title",
    controls: "media-panel-logos",
    tabId: "media-tab-logos",
  },
  {
    id: "backgrounds",
    label: t("rom.active-backgrounds"),
    icon: "mdi-image-multiple-outline",
    controls: "media-panel-backgrounds",
    tabId: "media-tab-backgrounds",
  },
  {
    id: "overview-images",
    label: t("rom.active-overview-images"),
    icon: "mdi-view-dashboard-outline",
    controls: "media-panel-overview-images",
    tabId: "media-tab-overview-images",
  },
  {
    id: "soundtrack",
    label: t("rom.soundtrack"),
    icon: "mdi-music-note-outline",
    controls: "media-panel-soundtrack",
    tabId: "media-tab-soundtrack",
  },
]);
const coverTarget = computed<PcCoverMediaTarget>(() => ({
  endpoint: `/roms/${props.rom.id}/media`,
  uploadEndpoint: `/roms/${props.rom.id}/media/upload`,
  selectionEndpoint: `/roms/${props.rom.id}/media/cover`,
  expectedVersion: props.rom.updated_at ?? null,
  candidates: (props.rom.owned_media ?? [])
    .filter(
      (candidate) =>
        candidate.role === "cover" &&
        candidate.state === "active" &&
        candidate.owned_path,
    )
    .map((candidate) => ({
      id: candidate.id,
      role: "cover" as const,
      owned_path: candidate.owned_path,
      origin: candidate.origin,
      provider: candidate.provider,
    })),
  activeCandidateId: props.rom.active_owned_cover_media_id ?? null,
  legacyCoverUrl:
    props.rom.original_cover_path_large ??
    props.rom.original_cover_path_small ??
    props.rom.original_cover_url ??
    null,
  supportsOriginalSelection: true,
  contentUrl: (candidateId) =>
    `/api/roms/${props.rom.id}/media/${candidateId}/content`,
  refresh: props.refresh,
}));
</script>

<template>
  <div class="r-v2-media">
    <aside class="r-v2-media__sidebar">
      <ZATabNav
        v-model="subTab"
        :items="subtabDefs"
        variant="pill"
        orientation="vertical"
      />
    </aside>

    <div class="r-v2-media__content">
      <p v-if="ownedMediaProviders.length" class="r-v2-media__provenance">
        {{
          t("rom.owned-media-provenance-provider", {
            provider: ownedMediaProviders.join(", "),
          })
        }}
      </p>
      <section
        id="media-panel-cover"
        v-show="subTab === 'cover'"
        class="r-v2-media__panel"
        role="tabpanel"
        aria-labelledby="media-tab-cover"
      >
        <PcLocalMediaReview
          v-if="isPcRom"
          :rom-id="rom.id"
          @applied="refresh"
        />
        <PcCoverMediaTab :rom-id="rom.id" :target="coverTarget" />
      </section>
      <!-- All subtab sections stay mounted (v-show, not v-if). The manual,
           soundtrack and screenshots panels are heavy defineAsyncComponent
           loads — un/remounting them on every subtab switch causes a visible
           main-thread freeze (the PDF parser is the worst offender). With
           v-show the cost is paid once on Media tab entry and switching is a
           CSS toggle. -->
      <!-- Manual subtab — its own component (PDF / Markdown viewer with an
           entry selector; scrolls independently). -->
      <section
        id="media-panel-manual"
        v-show="subTab === 'manual'"
        class="r-v2-media__panel"
        role="tabpanel"
        aria-labelledby="media-tab-manual"
      >
        <ManualSubtab
          :rom="rom"
          @pdf-document-focus-change="emit('pdf-document-focus-change', $event)"
        />
      </section>

      <!-- Screenshots subtab — its own component (ROM / Mine / Community
           sections, per-user public/private). -->
      <section
        id="media-panel-screenshots"
        v-show="subTab === 'screenshots'"
        class="r-v2-media__panel"
        role="tabpanel"
        aria-labelledby="media-tab-screenshots"
      >
        <ScreenshotsSubtab :rom="rom" />
      </section>

      <!-- Artwork subtab — read-only gallery of scraped art assets
           (bezel / logo / marquee / box art / fan art / videos). -->
      <section
        id="media-panel-artwork"
        v-show="subTab === 'artwork'"
        class="r-v2-media__panel"
        role="tabpanel"
        aria-labelledby="media-tab-artwork"
      >
        <ArtworkSubtab :rom="rom" />
      </section>

      <section
        id="media-panel-heroes"
        v-show="subTab === 'heroes'"
        class="r-v2-media__panel"
        role="tabpanel"
        aria-labelledby="media-tab-heroes"
      >
        <HeroSubtab :rom="rom" />
      </section>

      <section
        id="media-panel-logos"
        v-show="subTab === 'logos'"
        class="r-v2-media__panel"
        role="tabpanel"
        aria-labelledby="media-tab-logos"
      >
        <LogoSubtab :rom="rom" />
      </section>

      <section
        id="media-panel-backgrounds"
        v-show="subTab === 'backgrounds'"
        class="r-v2-media__panel"
        role="tabpanel"
        aria-labelledby="media-tab-backgrounds"
      >
        <ActiveRomMediaPlacements
          :rom="rom"
          surface="background"
          :refresh="refresh"
        />
      </section>
      <section
        id="media-panel-overview-images"
        v-show="subTab === 'overview-images'"
        class="r-v2-media__panel"
        role="tabpanel"
        aria-labelledby="media-tab-overview-images"
      >
        <ActiveRomMediaPlacements
          :rom="rom"
          surface="overview"
          :refresh="refresh"
        />
      </section>

      <!-- Soundtrack subtab -->
      <section
        id="media-panel-soundtrack"
        v-show="subTab === 'soundtrack'"
        class="r-v2-media__panel"
        role="tabpanel"
        aria-labelledby="media-tab-soundtrack"
      >
        <SoundtrackPanel :rom="rom" class="r-v2-media__soundtrack" />
      </section>
    </div>
  </div>
</template>

<style scoped>
.r-v2-media {
  display: flex;
  align-items: stretch;
  gap: 24px;
  /* Fills the parent tab panel exactly so the PDF viewer (inside the
     manual section) can size to 100% without forcing the outer panel
     to scroll — the PDF has its own internal scroll. */
  height: 100%;
  min-height: 0;
}

.r-v2-media__sidebar {
  width: 220px;
  flex-shrink: 0;
}

.r-v2-media__content {
  flex: 1;
  min-width: 0;
  /* Flex column so the active subtab section (the only visible one
     via v-show) can use `flex: 1` to fill the row's height. */
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.r-v2-media__provenance {
  margin: 0 0 var(--r-space-2);
  color: var(--r-color-fg-muted);
  font-size: var(--r-font-size-sm);
}

/* Panels — each subtab section fills the content height so its
   children (manual / soundtrack / screenshots) can stretch to 100%
   without forcing an outer scrollbar. */
.r-v2-media__panel {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-3);
  flex: 1;
  min-height: 0;
}

html[data-bp~="xs"] .r-v2-media {
  flex-direction: column;
  gap: 14px;
}
html[data-bp~="xs"] .r-v2-media__sidebar {
  width: auto;
}

/* Soundtrack — the v1 player has its own internal styling; wrap in an
   elevated container so it blends with v2 tokens. */
.r-v2-media__soundtrack {
  border: 1px solid var(--r-color-border);
  border-radius: var(--r-radius-md);
  background: var(--r-color-bg-elevated);
}
</style>
