<script setup lang="ts">
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import type { DownloadOrderEntryResponse } from "@/__generated__";
import { groupNativeReconstructionNames } from "@/v2/composables/useBrowserDownloadQueue/nativeHandoff";

const props = defineProps<{ entries: DownloadOrderEntryResponse[] }>();
const { t } = useI18n();
const groups = computed(() =>
  groupNativeReconstructionNames(
    props.entries
      .filter((entry) => entry.kind === "transfer_part")
      .map((entry) => ({
        destination: entry.destination,
        ordinal: entry.part_ordinal ?? entry.ordinal + 1,
      })),
  ),
);
</script>

<template>
  <section v-if="groups.length" class="download-reconstruction">
    <p>{{ t("rom.download-reconstruction-guidance") }}</p>
    <ul>
      <li v-for="group in groups" :key="group.destination">
        <strong>{{ group.destination }}</strong>
        <ol>
          <li v-for="part in group.parts" :key="part.name">{{ part.name }}</li>
        </ol>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.download-reconstruction {
  display: grid;
  gap: var(--r-space-2);
}
.download-reconstruction p,
.download-reconstruction ul {
  margin: 0;
}
</style>
