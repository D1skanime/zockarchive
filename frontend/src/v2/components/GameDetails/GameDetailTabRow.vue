<script setup lang="ts">
import { ZATabNav, type ZATabNavItem } from "@v2/lib";
import PrevNextNav from "@/v2/components/GameDetails/PrevNextNav.vue";

defineProps<{
  modelValue: string;
  items: ZATabNavItem[];
  romId: number;
  platformId: number;
}>();

const emit = defineEmits<{ "update:modelValue": [value: string] }>();
</script>

<template>
  <div class="r-v2-det-tab-row">
    <ZATabNav
      :model-value="modelValue"
      :items="items"
      class="r-v2-det-tab-row__tabs"
      @update:model-value="emit('update:modelValue', $event)"
    />
    <PrevNextNav
      class="r-v2-det-tab-row__neighbours"
      :rom-id="romId"
      :platform-id="platformId"
    />
  </div>
</template>

<style scoped>
.r-v2-det-tab-row {
  display: flex;
  align-items: center;
  gap: var(--r-space-3);
  min-width: 0;
  margin: 0 0 var(--r-space-4);
  border-bottom: 1px solid var(--r-color-border);
}
.r-v2-det-tab-row__tabs {
  flex: 1;
  min-width: 0;
}
.r-v2-det-tab-row__neighbours {
  padding-bottom: var(--r-space-2);
}
html[data-bp~="lg"] .r-v2-det-tab-row__neighbours :deep(.v-btn__content) {
  font-size: 0;
}
html[data-bp~="sm-and-down"] .r-v2-det-tab-row {
  align-items: flex-end;
  margin-inline: var(--r-row-pad);
}
</style>
