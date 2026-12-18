<script setup lang="ts">
import { ZATabNav, type ZATabNavItem } from "@v2/lib";
import PrevNextNav from "@/v2/components/GameDetails/PrevNextNav.vue";
import { useBreakpoint } from "@/v2/composables/useBreakpoint";

defineProps<{
  modelValue: string;
  items: ZATabNavItem[];
  romId: number;
  platformId: number;
}>();

const emit = defineEmits<{ "update:modelValue": [value: string] }>();

const { detailStacked, detailNeighbourText } = useBreakpoint();
</script>

<template>
  <div class="r-v2-det-tab-row">
    <div class="r-v2-det-tab-row__primary">
      <div class="r-v2-det-tab-row__rail">
        <ZATabNav
          :model-value="modelValue"
          :items="items"
          class="r-v2-det-tab-row__tabs"
          @update:model-value="emit('update:modelValue', $event)"
        />
      </div>
      <PrevNextNav
        v-if="detailNeighbourText"
        class="r-v2-det-tab-row__neighbours"
        presentation="text"
        :rom-id="romId"
        :platform-id="platformId"
      />
      <PrevNextNav
        v-else-if="!detailStacked"
        class="r-v2-det-tab-row__neighbours"
        presentation="icon"
        :rom-id="romId"
        :platform-id="platformId"
      />
    </div>
    <PrevNextNav
      v-if="detailStacked"
      class="r-v2-det-tab-row__stacked-neighbours"
      presentation="stacked"
      :rom-id="romId"
      :platform-id="platformId"
    />
  </div>
</template>

<style scoped>
.r-v2-det-tab-row {
  --r-tab-nav-scale: var(--r-det-scale, 1);
  --r-prev-next-scale: var(--r-det-scale, 1);
  min-width: 0;
  margin: 0 0 var(--r-det-tab-row-margin, var(--r-space-4));
}
.r-v2-det-tab-row__primary {
  display: flex;
  align-items: center;
  gap: var(--r-det-tab-row-gap, var(--r-space-3));
  min-width: 0;
  border-bottom: 1px solid var(--r-color-border);
}
.r-v2-det-tab-row__rail {
  flex: 1 1 auto;
  min-width: 0;
}
.r-v2-det-tab-row__tabs {
  min-width: 0;
}
.r-v2-det-tab-row__neighbours {
  padding-bottom: calc(var(--r-space-2) * var(--r-det-scale, 1));
}
.r-v2-det-tab-row__stacked-neighbours {
  padding-block: calc(var(--r-space-3) * var(--r-det-scale, 1));
}
html[data-bp~="detail-stacked"] .r-v2-det-tab-row {
  margin-inline: var(--r-row-pad);
}
</style>
