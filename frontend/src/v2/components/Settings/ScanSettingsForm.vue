<script setup lang="ts">
import { ZAIcon, ZASelect } from "@v2/lib";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import type { MetadataMediaType } from "@/__generated__";
import ScanPriorityList from "@/v2/components/Settings/ScanPriorityList.vue";
import SettingsSection from "@/v2/components/Settings/SettingsSection.vue";
import SettingsSubsection from "@/v2/components/Settings/SettingsSubsection.vue";
import SettingsToggleRow from "@/v2/components/Settings/SettingsToggleRow.vue";
import type { ScanForm } from "@/v2/components/Settings/scanSettingsForm";

interface Props {
  form: ScanForm;
  canEdit: boolean;
}

const props = defineProps<Props>();
const { t } = useI18n();

const PROVIDER_LABELS: Record<string, string> = {
  igdb: "IGDB",
  moby: "MobyGames",
  ss: "ScreenScraper",
  ra: "RetroAchievements",
  launchbox: "LaunchBox",
  hasheous: "Hasheous",
  tgdb: "TheGamesDB",
  sgdb: "SteamGridDB",
  flashpoint: "Flashpoint",
  hltb: "HowLongToBeat",
  gamelist: "ES-DE gamelist",
  libretro: "Libretro",
  playmatch: "Playmatch",
};
const METADATA_SOURCES = [
  "igdb",
  "moby",
  "ss",
  "ra",
  "launchbox",
  "gamelist",
  "hasheous",
  "tgdb",
  "flashpoint",
  "hltb",
  "sgdb",
  "libretro",
  "playmatch",
].map((value) => ({ value, label: PROVIDER_LABELS[value] }));
const ARTWORK_SOURCES = [
  "sgdb",
  "igdb",
  "moby",
  "ss",
  "libretro",
  "ra",
  "launchbox",
  "gamelist",
  "hasheous",
  "tgdb",
  "flashpoint",
  "hltb",
  "playmatch",
].map((value) => ({ value, label: PROVIDER_LABELS[value] }));
const REGION_SUGGESTIONS = [
  "us",
  "wor",
  "ss",
  "eu",
  "jp",
  "uk",
  "fr",
  "de",
  "it",
  "sp",
  "br",
  "ca",
  "au",
  "kr",
  "cn",
  "tw",
  "hk",
  "ru",
  "nl",
  "se",
  "no",
  "fi",
].map((value) => ({ value, label: value }));
const LANGUAGE_SUGGESTIONS = [
  "en",
  "fr",
  "de",
  "es",
  "it",
  "pt",
  "nl",
  "ja",
  "ko",
  "zh",
  "ru",
  "pl",
  "sv",
  "da",
  "no",
  "fi",
  "ar",
  "el",
].map((value) => ({ value, label: value }));
const MEDIA_TYPES: MetadataMediaType[] = [
  "box2d",
  "box3d",
  "box2d_back",
  "box2d_side",
  "miximage",
  "miximage_v2",
  "physical",
  "screenshot",
  "title_screen",
  "fanart",
  "marquee",
  "logo",
  "bezel",
  "manual",
  "video",
  "video_normalized",
];
const THUMBNAIL_TYPES: MetadataMediaType[] = [
  "box2d",
  "box3d",
  "miximage",
  "miximage_v2",
  "physical",
];
const IMAGE_TYPES: MetadataMediaType[] = [
  "title_screen",
  "miximage",
  "miximage_v2",
  "box2d",
  "screenshot",
];

const mediaLabel = (value: string) =>
  t(`settings.media-${value.replaceAll("_", "-")}`);
const mediaItems = computed(() =>
  MEDIA_TYPES.map((value) => ({ title: mediaLabel(value), value })),
);
const thumbnailItems = computed(() =>
  THUMBNAIL_TYPES.map((value) => ({ title: mediaLabel(value), value })),
);
const imageItems = computed(() =>
  IMAGE_TYPES.map((value) => ({ title: mediaLabel(value), value })),
);

function setMedia(value: unknown) {
  props.form.media = (value as string[]) ?? [];
}
</script>

<template>
  <SettingsSection
    :title="t('settings.scan-metadata-priority')"
    icon="mdi-database-cog-outline"
  >
    <p class="r-v2-scan-settings__desc">
      {{ t("settings.scan-metadata-priority-desc") }}
    </p>
    <ScanPriorityList
      v-model="form.metadata"
      :sources="METADATA_SOURCES"
      :disabled="!canEdit"
    />
  </SettingsSection>

  <SettingsSection
    :title="t('settings.scan-artwork-priority')"
    icon="mdi-image-multiple-outline"
  >
    <p class="r-v2-scan-settings__desc">
      {{ t("settings.scan-artwork-priority-desc") }}
    </p>
    <ScanPriorityList
      v-model="form.artwork"
      :sources="ARTWORK_SOURCES"
      :disabled="!canEdit"
    />
    <SettingsSubsection
      :title="t('settings.scan-artwork-overrides')"
      icon="mdi-tune-variant"
    >
      <p class="r-v2-scan-settings__desc mb-4">
        {{ t("settings.scan-artwork-overrides-desc") }}
      </p>
      <SettingsToggleRow
        v-model="form.coverEnabled"
        :title="t('settings.scan-override-cover')"
        :disabled="!canEdit"
      />
      <ScanPriorityList
        v-if="form.coverEnabled"
        v-model="form.cover"
        :sources="ARTWORK_SOURCES"
        :disabled="!canEdit"
      />
      <SettingsToggleRow
        v-model="form.screenshotEnabled"
        :title="t('settings.scan-override-screenshot')"
        :disabled="!canEdit"
      />
      <ScanPriorityList
        v-if="form.screenshotEnabled"
        v-model="form.screenshot"
        :sources="ARTWORK_SOURCES"
        :disabled="!canEdit"
      />
      <SettingsToggleRow
        v-model="form.manualEnabled"
        :title="t('settings.scan-override-manual')"
        :disabled="!canEdit"
      />
      <ScanPriorityList
        v-if="form.manualEnabled"
        v-model="form.manual"
        :sources="ARTWORK_SOURCES"
        :disabled="!canEdit"
      />
    </SettingsSubsection>
  </SettingsSection>

  <SettingsSection :title="t('settings.scan-region-priority')" icon="mdi-earth">
    <p class="r-v2-scan-settings__desc">
      {{ t("settings.scan-region-priority-desc") }}
    </p>
    <ScanPriorityList
      v-model="form.region"
      :sources="REGION_SUGGESTIONS"
      :input-placeholder="t('settings.scan-region-placeholder')"
      allow-custom
      :disabled="!canEdit"
    />
  </SettingsSection>

  <SettingsSection
    :title="t('settings.scan-language-priority')"
    icon="mdi-translate"
  >
    <p class="r-v2-scan-settings__desc">
      {{ t("settings.scan-language-priority-desc") }}
    </p>
    <ScanPriorityList
      v-model="form.language"
      :sources="LANGUAGE_SUGGESTIONS"
      :input-placeholder="t('settings.scan-language-placeholder')"
      allow-custom
      :disabled="!canEdit"
    />
  </SettingsSection>

  <SettingsSection :title="t('settings.scan-media')" icon="mdi-multimedia">
    <div class="r-v2-scan-settings__field">
      <p class="r-v2-scan-settings__desc">
        {{ t("settings.scan-media-desc") }}
      </p>
      <ZASelect
        :model-value="form.media"
        :items="mediaItems"
        multiple
        searchable
        :disabled="!canEdit"
        :placeholder="t('settings.scan-media-placeholder')"
        hide-details
        @update:model-value="setMedia"
      />
      <p class="r-v2-scan-settings__note">
        <ZAIcon icon="mdi-information-outline" size="13" />{{
          t("settings.scan-media-note")
        }}
      </p>
    </div>
  </SettingsSection>

  <SettingsSection
    :title="t('settings.scan-gamelist')"
    icon="mdi-file-export-outline"
  >
    <div
      class="r-v2-scan-settings__toggle-grid r-v2-scan-settings__toggle-grid--single"
    >
      <SettingsToggleRow
        v-model="form.gamelistExport"
        :title="t('settings.scan-gamelist-export')"
        :description="t('settings.scan-gamelist-export-desc')"
        :disabled="!canEdit"
      />
    </div>
    <div class="r-v2-scan-settings__field r-v2-scan-settings__field--bordered">
      <ZASelect
        v-model="form.gamelistThumbnail"
        :items="thumbnailItems"
        prefix-label="stacked"
        :disabled="!canEdit || !form.gamelistExport"
        hide-details
      >
        <template #prefix-label>{{
          t("settings.scan-gamelist-thumbnail")
        }}</template>
      </ZASelect>
      <ZASelect
        v-model="form.gamelistImage"
        :items="imageItems"
        prefix-label="stacked"
        :disabled="!canEdit || !form.gamelistExport"
        hide-details
      >
        <template #prefix-label>{{
          t("settings.scan-gamelist-image")
        }}</template>
      </ZASelect>
    </div>
  </SettingsSection>

  <SettingsSection
    :title="t('settings.scan-pegasus')"
    icon="mdi-file-export-outline"
  >
    <div
      class="r-v2-scan-settings__toggle-grid r-v2-scan-settings__toggle-grid--single"
    >
      <SettingsToggleRow
        v-model="form.pegasusExport"
        :title="t('settings.scan-pegasus-export')"
        :description="t('settings.scan-pegasus-export-desc')"
        :disabled="!canEdit"
      />
    </div>
  </SettingsSection>
</template>

<style scoped>
.r-v2-scan-settings__desc {
  margin: 0;
  padding: 16px 16px 0;
  color: var(--r-color-fg-muted);
  font-size: 13px;
  line-height: 1.5;
  max-width: 680px;
}
.r-v2-scan-settings__field .r-v2-scan-settings__desc {
  padding: 0;
}
.r-v2-scan-settings__field {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.r-v2-scan-settings__field--bordered {
  border-top: 1px solid var(--r-color-border);
}
.r-v2-scan-settings__note {
  margin: 0;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--r-color-fg-faint);
}
.r-v2-scan-settings__toggle-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1px;
  background: var(--r-color-border);
}
.r-v2-scan-settings__toggle-grid--single {
  grid-template-columns: 1fr;
}
html[data-bp~="xs"] .r-v2-scan-settings__toggle-grid {
  grid-template-columns: 1fr;
}
</style>
