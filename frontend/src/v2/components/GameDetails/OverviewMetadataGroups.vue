<script setup lang="ts">
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import type { UserCollectionSchema } from "@/__generated__";
import { toBrowserLocale } from "@/utils";
import CollectionTile, {
  type Kind,
} from "@/v2/components/Collections/CollectionTile.vue";
import AgeRatingBadges from "@/v2/components/GameDetails/AgeRatingBadges.vue";
import type { InfoGridSection } from "@/v2/components/GameDetails/InfoGrid.vue";
import InfoGrid from "@/v2/components/GameDetails/InfoGrid.vue";
import PlayerCountBadge from "@/v2/components/GameDetails/PlayerCountBadge.vue";
import { useWebpSupport } from "@/v2/composables/useWebpSupport";
import storeCollections from "@/v2/data/adapters/legacy/stores/collections";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { collectionCoverList } from "@/v2/utils/collectionCovers";

const props = defineProps<{
  rom: DetailedRom;
  sections: InfoGridSection[];
  revision: string | null;
  lastPlayed: string | null;
  playerCount: string | null;
  gameModes?: string[];
  userCollections: UserCollectionSchema[];
}>();

const { t, locale } = useI18n();
const collectionsStore = storeCollections();
const { toWebp } = useWebpSupport();
const hasAgeRatings = computed(
  () => (props.rom.metadatum?.age_ratings?.length ?? 0) > 0,
);
const hasQuickFacts = computed(
  () => !!props.playerCount || (props.gameModes?.length ?? 0) > 0,
);
const gameModes = computed(() => props.gameModes ?? []);
const releaseDate = computed(() => {
  const timestamp = props.rom.metadatum?.pc_release_date ?? null;
  if (!timestamp) return null;
  return new Date(Number(timestamp) * 1000).toLocaleDateString(
    toBrowserLocale(locale.value),
    { day: "2-digit", month: "short", year: "numeric" },
  );
});
const hasPcFacts = computed(() => !!releaseDate.value);
const hasProviderCollections = computed(() =>
  props.sections.some(
    (section) =>
      section.group === "game-information" && section.items.length > 0,
  ),
);

type CollectionTileEntry = {
  id: number;
  key: string;
  name: string;
  rom_count: number;
  covers: string[];
  link: string;
  kind: Kind;
};

const userCollectionTiles = computed<CollectionTileEntry[]>(() =>
  props.userCollections.map((collection) => {
    const full = collection.is_smart
      ? collectionsStore.getSmartCollection(collection.id)
      : collectionsStore.getCollection(collection.id);

    return {
      id: collection.id,
      key: collection.is_smart
        ? `smart-${collection.id}`
        : `regular-${collection.id}`,
      name: full?.name ?? collection.name,
      rom_count: full?.rom_count ?? 0,
      covers: full ? collectionCoverList(full, toWebp) : [],
      link: collection.is_smart
        ? `/collection/smart/${collection.id}`
        : `/collection/${collection.id}`,
      kind: collection.is_smart ? "smart" : "regular",
    };
  }),
);
</script>

<template>
  <div class="overview-metadata-groups__primary-grid">
    <section
      v-if="
        revision ||
        lastPlayed ||
        hasQuickFacts ||
        hasPcFacts ||
        hasProviderCollections ||
        userCollectionTiles.length
      "
      class="overview-metadata-groups__group"
    >
      <h4 class="overview-metadata-groups__heading">{{ t("rom.info") }}</h4>
      <div class="overview-metadata-groups__facts">
        <div v-if="revision" class="overview-metadata-groups__row">
          <div class="overview-metadata-groups__label">
            {{ t("rom.revision") }}
          </div>
          <div class="overview-metadata-groups__field">{{ revision }}</div>
        </div>
        <div v-if="lastPlayed" class="overview-metadata-groups__row">
          <div class="overview-metadata-groups__label">
            {{ t("rom.last-played") }}
          </div>
          <div class="overview-metadata-groups__field">{{ lastPlayed }}</div>
        </div>
        <div v-if="releaseDate" class="overview-metadata-groups__row">
          <div class="overview-metadata-groups__label">
            {{ t("rom.pc-release") }}
          </div>
          <div class="overview-metadata-groups__field">{{ releaseDate }}</div>
        </div>
        <div v-if="playerCount" class="overview-metadata-groups__row">
          <div class="overview-metadata-groups__label">
            {{ t("rom.player-count") }}
          </div>
          <div class="overview-metadata-groups__field">
            <PlayerCountBadge :value="playerCount" />
          </div>
        </div>
        <div v-if="gameModes.length" class="overview-metadata-groups__row">
          <div class="overview-metadata-groups__label">
            {{ t("rom.game-modes") }}
          </div>
          <div class="overview-metadata-groups__field">
            {{ gameModes.join(", ") }}
          </div>
        </div>
        <InfoGrid
          :sections="sections"
          :groups="['game-information']"
          :platform-id="rom.platform_id"
        />
        <div
          v-if="userCollectionTiles.length"
          class="overview-metadata-groups__row overview-metadata-groups__row--tiles overview-metadata-groups__row--user-collections"
        >
          <div class="overview-metadata-groups__label">
            {{ t("rom.manage-collections") }}
          </div>
          <div
            class="overview-metadata-groups__field overview-metadata-groups__field--scroll-x"
          >
            <CollectionTile
              v-for="collection in userCollectionTiles"
              :id="collection.id"
              :key="collection.key"
              :to="collection.link"
              :name="collection.name"
              :rom-count="collection.rom_count"
              :covers="collection.covers"
              :kind="collection.kind"
              variant="row"
            />
          </div>
        </div>
      </div>
    </section>

    <section
      v-if="
        sections.some(
          (section) =>
            section.group === 'genre-and-themes' && section.items.length,
        )
      "
      class="overview-metadata-groups__group"
    >
      <h4 class="overview-metadata-groups__heading">
        {{ t("rom.genres") }} {{ t("common.and") }} {{ t("rom.themes") }}
      </h4>
      <InfoGrid
        :sections="sections"
        :groups="['genre-and-themes']"
        :platform-id="rom.platform_id"
      />
    </section>

    <section
      v-if="
        sections.some(
          (section) =>
            section.group === 'development-and-world' && section.items.length,
        )
      "
      class="overview-metadata-groups__group"
    >
      <h4 class="overview-metadata-groups__heading">
        {{ t("rom.companies") }} {{ t("common.and") }} {{ t("rom.franchises") }}
      </h4>
      <InfoGrid
        :sections="sections"
        :groups="['development-and-world']"
        :platform-id="rom.platform_id"
      />
    </section>
  </div>

  <section v-if="hasAgeRatings" class="overview-metadata-groups__group">
    <h4 class="overview-metadata-groups__heading">
      {{ t("rom.age-ratings") }}
    </h4>
    <AgeRatingBadges :rom="rom" />
  </section>
</template>

<style scoped>
.overview-metadata-groups__primary-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1.15fr);
  gap: var(--r-space-6);
}

.overview-metadata-groups__group,
.overview-metadata-groups__facts {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--r-space-4);
}

.overview-metadata-groups__row {
  display: grid;
  grid-template-columns: minmax(0, 120px) minmax(0, 1fr);
  align-items: center;
  gap: var(--r-space-4);
}

.overview-metadata-groups__heading,
.overview-metadata-groups__label {
  font-size: 10.5px;
  font-weight: var(--r-font-weight-bold);
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--r-color-fg-faint);
}

.overview-metadata-groups__heading {
  margin: 0;
  font-size: 11px;
  letter-spacing: 0.1em;
}

.overview-metadata-groups__field {
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 12px;
}

.overview-metadata-groups__row--tiles {
  align-items: flex-start;
}

.overview-metadata-groups__row--user-collections {
  border-top: 1px solid var(--r-color-border);
  padding-top: var(--r-space-3);
}

.overview-metadata-groups__row--tiles .overview-metadata-groups__label {
  padding-top: 8px;
}

.overview-metadata-groups__field--scroll-x {
  flex-wrap: nowrap;
  gap: 18px;
  padding: 6px 4px 10px;
  overflow-x: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--r-color-border-strong) transparent;
}

.overview-metadata-groups__field--scroll-x::-webkit-scrollbar {
  height: 6px;
}

.overview-metadata-groups__field--scroll-x::-webkit-scrollbar-thumb {
  background: var(--r-color-border-strong);
  border-radius: 3px;
}

html[data-bp~="detail-stacked"] .overview-metadata-groups__row,
html[data-bp~="xs"] .overview-metadata-groups__row {
  grid-template-columns: minmax(0, 1fr);
  gap: var(--r-space-2);
}

html[data-bp~="detail-stacked"] .overview-metadata-groups__primary-grid,
html[data-bp~="xs"] .overview-metadata-groups__primary-grid {
  grid-template-columns: minmax(0, 1fr);
}
</style>
