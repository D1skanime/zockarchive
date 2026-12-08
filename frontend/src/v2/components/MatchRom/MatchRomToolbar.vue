<script setup lang="ts">
import {
  ZABtn,
  ZAIcon,
  ZASelect,
  ZASliderBtnGroup,
  ZATextField,
} from "@v2/lib";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import MatchRomProviderFilter from "./MatchRomProviderFilter.vue";
import type { MatchVariant } from "./types";
import type { MatchSourceFilter } from "./useMatchRomSourceFilters";

const props = defineProps<{
  sourceFilters: MatchSourceFilter[];
  variant: MatchVariant;
  searchText: string;
  searchBy: "Name" | "ID";
  searching: boolean;
}>();

const emit = defineEmits<{
  toggleSource: [name: MatchSourceFilter["name"]];
  "update:variant": [variant: MatchVariant];
  "update:searchText": [searchText: string];
  "update:searchBy": [searchBy: "Name" | "ID"];
  search: [];
}>();

const { t } = useI18n();
const variantItems = computed(() => [
  {
    id: "grid" as const,
    icon: "mdi-view-grid-outline",
    ariaLabel: t("rom.match-rom-grid-label"),
    title: t("rom.match-rom-grid-title"),
  },
  {
    id: "list" as const,
    icon: "mdi-view-list",
    ariaLabel: t("rom.match-rom-list-label"),
    title: t("rom.match-rom-list-title"),
  },
]);

function updateSearchBy(value: unknown) {
  if (value === "Name" || value === "ID") {
    emit("update:searchBy", value);
  }
}
</script>

<template>
  <div class="r-v2-match__toolbar">
    <div class="r-v2-match__filters">
      <span class="r-v2-match__filters-label">{{ t("common.filter") }}</span>
      <MatchRomProviderFilter
        v-for="filter in sourceFilters"
        :key="filter.name"
        v-bind="filter"
        @toggle="emit('toggleSource', filter.name)"
      />
      <div class="r-v2-match__filters-end">
        <ZASliderBtnGroup
          :model-value="variant"
          :items="variantItems"
          variant="segmented"
          :aria-label="t('rom.match-flow-variant')"
          @update:model-value="emit('update:variant', $event)"
        />
      </div>
    </div>

    <div class="r-v2-match__search-row">
      <ZATextField
        id="r-v2-match-search"
        :model-value="searchText"
        prefix-label="inline"
        :placeholder="t('common.search')"
        :disabled="searching"
        density="comfortable"
        hide-details
        clearable
        @update:model-value="emit('update:searchText', $event)"
        @keyup.enter="emit('search')"
      >
        <template #prefix-label
          ><ZAIcon icon="mdi-magnify" size="14"
        /></template>
      </ZATextField>
      <ZASelect
        :model-value="searchBy"
        :disabled="searching"
        :label="t('rom.match-by-label')"
        variant="outlined"
        density="comfortable"
        hide-details
        :items="[
          { title: t('rom.search-by-id'), value: 'ID' },
          { title: t('rom.search-by-name'), value: 'Name' },
        ]"
        class="r-v2-match__by"
        @update:model-value="updateSearchBy"
      />
      <ZABtn
        variant="flat"
        color="primary"
        prepend-icon="mdi-search-web"
        class="r-v2-match__search-btn"
        :loading="searching"
        :disabled="searching"
        @click="emit('search')"
      >
        {{ t("common.search") }}
      </ZABtn>
    </div>
  </div>
</template>
