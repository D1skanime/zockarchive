<script setup lang="ts">
import { ZABtn, ZACheckbox } from "@v2/lib";
import { useI18n } from "vue-i18n";

defineProps<{
  selected: boolean;
  disabled?: boolean;
  label: string;
  subtitle?: string;
}>();
const emit = defineEmits<{
  select: [selected: boolean];
  edit: [];
}>();
const { t } = useI18n();
</script>

<template>
  <div class="download-selection-member">
    <ZACheckbox
      :model-value="selected"
      :disabled="disabled"
      :label="label"
      :subtitle="subtitle"
      @update:model-value="emit('select', $event)"
    />
    <ZABtn variant="text" size="small" @click.stop="emit('edit')">
      {{ t("common.edit") }}
    </ZABtn>
  </div>
</template>

<style scoped>
.download-selection-member {
  display: flex;
  align-items: center;
  gap: var(--r-space-2);
}
.download-selection-member > :first-child {
  flex: 1;
}
</style>
