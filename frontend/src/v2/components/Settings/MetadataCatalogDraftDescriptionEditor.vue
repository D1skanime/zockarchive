<script setup lang="ts">
import { ZABtn, ZASelect, ZATextField } from "@v2/lib";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useDescriptionEditor } from "@/v2/composables/useDescriptionEditor";

const props = defineProps<{
  draftId: number;
  descriptions: Record<string, string>;
}>();
const emit = defineEmits<{ save: [locale: string, value: string] }>();
const { locale, availableLocales } = useI18n();
const initialLocale = () =>
  typeof locale === "string" ? locale : locale.value;
const editor = useDescriptionEditor({
  entity: () => `catalog-draft:${props.draftId}`,
  locale: initialLocale,
  descriptions: () => props.descriptions,
  expectedVersion: () => "draft",
});
const locales = computed(() => [
  ...new Set([...(availableLocales ?? []), editor.selectedLocale.value]),
]);

function save() {
  const capture = editor.beginSave();
  if (!capture) return;
  emit("save", capture.locale, capture.draft);
  editor.finishSave(capture, "draft");
}
</script>

<template>
  <div class="d-flex flex-column ga-2">
    <ZASelect
      v-model="editor.selectedLocale"
      :items="locales"
      :label="t('settings.language')"
      :disabled="editor.dirty || editor.saving"
    />
    <ZATextField
      v-model="editor.draft"
      multiline
      :rows="5"
      :label="t('settings.description')"
      :disabled="editor.saving"
    />
    <div class="d-flex flex-wrap ga-2">
      <ZABtn variant="text" :disabled="!editor.dirty" @click="editor.cancel">
        {{ t("common.cancel") }}
      </ZABtn>
      <ZABtn :disabled="!editor.dirty" :loading="editor.saving" @click="save">
        {{ t("common.save") }}
      </ZABtn>
    </div>
  </div>
</template>
