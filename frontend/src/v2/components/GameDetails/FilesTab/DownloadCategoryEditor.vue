<script setup lang="ts">
import { ZABtn, ZADialog, ZASelect } from "@v2/lib";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { DownloadCategory } from "@/__generated__";
import {
  downloadCategoryLabel,
  downloadCategoryOptions,
  type CategoryChoice,
} from "./downloadCategoryPresentation";

const props = defineProps<{
  files: { id: number; file_name: string; category: DownloadCategory | null }[];
  loading: boolean;
}>();
const emit = defineEmits<{
  save: [category: CategoryChoice, resetToDetected?: boolean];
}>();
const open = defineModel<boolean>({ required: true });
const { t } = useI18n();
const category = ref<DownloadCategory>("unassigned");
const isBatch = computed(() => props.files.length > 1);
const categoryItems = computed(() => downloadCategoryOptions(t));
const currentCategories = computed(() =>
  [...new Set(props.files.map((file) => file.category))]
    .map((value) => downloadCategoryLabel(value, t))
    .join(", "),
);

watch(open, (visible) => {
  if (visible) category.value = props.files[0]?.category ?? "unassigned";
});
</script>

<template>
  <ZADialog v-model="open" icon="mdi-pencil" width="520">
    <template #header>{{ t("common.edit") }} · {{ t("rom.files") }}</template>
    <template #content>
      <p v-if="isBatch">{{ files.length }} {{ t("rom.files") }}</p>
      <p v-else class="r-v2-category-editor__file">{{ files[0]?.file_name }}</p>
      <p>{{ currentCategories }}</p>
      <ZASelect
        v-model="category"
        :items="categoryItems"
        :label="t('common.edit')"
      />
    </template>
    <template #footer>
      <ZABtn variant="text" :disabled="loading" @click="open = false">
        {{ t("common.cancel") }}
      </ZABtn>
      <div class="r-v2-category-editor__spacer" />
      <ZABtn
        variant="outlined"
        :disabled="loading"
        @click="emit('save', null, true)"
      >
        {{ t("rom.download-category-reset") }}
      </ZABtn>
      <ZABtn :loading="loading" @click="emit('save', category)">
        {{ t("common.save") }}
      </ZABtn>
    </template>
  </ZADialog>
</template>

<style scoped>
.r-v2-category-editor__file {
  overflow-wrap: anywhere;
}
.r-v2-category-editor__spacer {
  flex: 1;
}
</style>
