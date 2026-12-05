import type { Meta, StoryObj } from "@storybook/vue3-vite";
import { ZAAvatar, ZASelect } from "@v2/lib";
import { ref } from "vue";
import type { Platform } from "@/stores/platforms";
import { compositionParameters } from "@/v2/storybook/compositionInventory";
import PlatformSelect from "../shared/PlatformSelect.vue";
import ScanProviderChip from "./ScanProviderChip.vue";

type Provider = {
  name: string;
  value: string;
  logo_path: string;
  disabled: string;
};

type ScanType = "new_platforms" | "quick" | "unmatched";

const platforms: Platform[] = [
  platform(1, "ps3", "PlayStation 3"),
  platform(2, "switch", "Nintendo Switch"),
  platform(3, "windows", "Windows"),
  platform(4, "snes", "Super Nintendo"),
  platform(5, "gba", "Game Boy Advance"),
];

const providers: Provider[] = [
  provider("IGDB", "igdb"),
  provider("SteamGridDB", "sgdb"),
  provider("ScreenScraper", "ss"),
];

const scanTypes: { title: string; subtitle: string; value: ScanType }[] = [
  {
    title: "Schnellscan",
    subtitle: "Neue und geänderte Spiele prüfen",
    value: "quick",
  },
  {
    title: "Neue Plattformen",
    subtitle: "Nur bisher unbekannte Plattformen prüfen",
    value: "new_platforms",
  },
  {
    title: "Nicht zugeordnete Spiele",
    subtitle: "Vorhandene Spiele ohne Metadaten erneut prüfen",
    value: "unmatched",
  },
];

function platform(id: number, fsSlug: string, displayName: string): Platform {
  return {
    id,
    slug: fsSlug,
    fs_slug: fsSlug,
    selection_key: fsSlug,
    rom_count: id * 12,
    name: displayName,
    display_name: displayName,
    igdb_slug: null,
    moby_slug: null,
    hltb_slug: null,
    libretro_slug: null,
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
    fs_size_bytes: 0,
    is_unidentified: false,
    is_identified: true,
    missing_from_fs: false,
    firmware_count: 0,
  };
}

function provider(name: string, value: string): Provider {
  return {
    name,
    value,
    logo_path: `/assets/scrappers/${value}.png`,
    disabled: "",
  };
}

function scanSelectorStory(width: string) {
  return () => ({
    components: { PlatformSelect, ScanProviderChip, ZAAvatar, ZASelect },
    setup() {
      return {
        platforms,
        providers,
        scanTypes,
        selectedPlatforms: ref(["ps3", "switch", "windows", "snes", "gba"]),
        selectedProviders: ref([providers[0], providers[1]]),
        scanType: ref<ScanType>("quick"),
        width,
      };
    },
    template: `
      <div :style="{ width, maxWidth: '100%', display: 'grid', gap: '20px' }">
        <PlatformSelect
          v-model="selectedPlatforms"
          :items="platforms"
          item-key="fs_slug"
          label="Plattformen"
          prefix-label="stacked"
          prepend-inner-icon="mdi-controller"
          multiple
          chips
          selected-list
          closable-chips
          show-all-option
        />
        <ZASelect
          v-model="selectedProviders"
          :items="providers"
          item-title="name"
          label="Metadatenanbieter"
          prefix-label="stacked"
          prepend-inner-icon="mdi-database-search"
          variant="outlined"
          multiple
          return-object
          chips
          selected-list
          closable-chips
          chip-tone="plain"
          show-all-option
        >
          <template #chip="{ item }">
            <ScanProviderChip :name="item.raw.name" :logo-path="item.raw.logo_path" />
          </template>
          <template #item="{ props: itemProps, item }">
            <li v-bind="itemProps">
              <ZAAvatar :image="item.raw.logo_path" size="22" rounded="sm" />
              <div class="r-select__item-title">{{ item.raw.name }}</div>
            </li>
          </template>
        </ZASelect>
        <ZASelect
          v-model="scanType"
          :items="scanTypes"
          label="Scan-Typ"
          prefix-label="stacked"
          prepend-inner-icon="mdi-magnify-scan"
          append-inner-icon="mdi-chevron-down"
          variant="outlined"
          density="default"
        >
          <template #item="{ props: itemProps, item }">
            <li v-bind="itemProps">
              <div class="r-select__item-stack">
                <div class="r-select__item-title">{{ item.title }}</div>
                <div class="r-select__item-subtitle">{{ item.raw.subtitle }}</div>
              </div>
            </li>
          </template>
        </ZASelect>
      </div>
    `,
  });
}

const meta: Meta<typeof ZASelect> = {
  title: "Im Einsatz/Scan/Auswahlfelder",
  component: ZASelect,
  parameters: compositionParameters("components/Scan/ScanSelectors.stories.ts"),
};

export default meta;

type Story = StoryObj<typeof ZASelect>;

export const Standard: Story = {
  name: "Auswahlfelder · benannte Auswahlzeilen",
  render: scanSelectorStory("560px"),
  parameters: {
    docs: {
      description: {
        story:
          "Die Feldfläche öffnet jeweils das vorhandene Menü. Entfernen wirkt nur auf die zugehörige benannte Zeile und öffnet das Menü nicht. Fokus und Tastatur verwenden denselben Aktivator wie Pointer und Touch.",
      },
    },
  },
};

export const Kompakt: Story = {
  name: "Auswahlfelder · kompakte Breite",
  render: scanSelectorStory("320px"),
  parameters: {
    docs: {
      description: {
        story:
          "Die gleiche Zusammensetzung in einer schmalen Breite. Alle gewählten Namen bleiben als getrennte Zeilen lesbar.",
      },
    },
  },
};
