<script setup lang="ts">
import DownloadOverview from "@/v2/components/Downloads/DownloadOverview.vue";
import type { BrowserQueueItem } from "@/v2/composables/useBrowserDownloadQueue";

defineProps<{
  romId: number;
  items?: BrowserQueueItem[];
  selectedManifestId?: string | null;
  componentLabels?: string[];
}>();
</script>

<template>
  <DownloadOverview :rom-id="romId" />
</template>
