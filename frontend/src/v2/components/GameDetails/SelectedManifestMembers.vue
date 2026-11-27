<script setup lang="ts">
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import type { PcComponentSchema } from "@/__generated__";
import { formatBytes } from "@/utils";

const props = defineProps<{
  components: PcComponentSchema[];
  selectedMemberIds: number[];
  romFileName?: string;
}>();
const { t } = useI18n();

const selectedManifestMembers = computed(() =>
  props.components
    .flatMap((component) => component.manifest_members)
    .filter((member) => props.selectedMemberIds.includes(member.id)),
);
const selectedBytes = computed(() =>
  selectedManifestMembers.value.reduce(
    (total, member) => total + member.size_bytes,
    0,
  ),
);

function memberLabel(member: PcComponentSchema["manifest_members"][number]) {
  return member.relative_path || props.romFileName || t("rom.file");
}
</script>

<template>
  <div
    v-if="selectedManifestMembers.length"
    class="download-selection__selected-members"
    aria-live="polite"
  >
    <span class="download-selection__selected-summary">
      {{ t("rom.download-selected") }}: {{ formatBytes(selectedBytes) }}
    </span>
    <ul class="download-selection__selected-paths">
      <li v-for="member in selectedManifestMembers" :key="member.id">
        {{ memberLabel(member) }}
      </li>
    </ul>
  </div>
</template>

<style scoped>
.download-selection__selected-members {
  display: flex;
  flex-direction: column;
  gap: var(--r-space-2);
  padding: var(--r-space-3);
  border: 1px solid var(--r-color-border);
  border-radius: var(--r-radius-md);
  background: var(--r-color-bg-elevated);
}

.download-selection__selected-summary,
.download-selection__selected-paths {
  color: var(--r-color-fg-secondary);
  font-size: var(--r-font-size-sm);
}

.download-selection__selected-paths {
  max-height: calc(var(--r-touch-target) * 4);
  margin: 0;
  padding-left: var(--r-space-4);
  overflow-y: auto;
}
</style>
