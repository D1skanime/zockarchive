<script setup lang="ts">
import { ZAAlert } from "@v2/lib";
import { computed } from "vue";
import { useI18n } from "vue-i18n";

defineOptions({ inheritAttrs: false });

const props = defineProps<{ providerHeader: string }>();

const { t } = useI18n();
const providers = computed(() => {
  const labels: Record<string, string> = {
    flashpoint: "Flashpoint",
    igdb: "IGDB",
    launchbox: "LaunchBox",
    moby: "MobyGames",
    sgdb: "SteamGridDB",
    ss: "ScreenScraper",
    steam: "Steam",
  };
  return props.providerHeader
    .split(",")
    .map((provider) => labels[provider])
    .filter((label): label is string => Boolean(label));
});
</script>

<template>
  <ZAAlert
    v-if="providers.length"
    type="warning"
    role="status"
    :text="`${t('rom.search-failed')}: ${providers.join(', ')}`"
  />
</template>
