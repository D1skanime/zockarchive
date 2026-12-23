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
const { locale, availableLocales, t } = useI18n();
const initialLocale = () =>
  typeof locale === "string" ? locale : locale.value;
const { selectedLocale, draft, dirty, saving, cancel, beginSave, finishSave } =
  useDescriptionEditor({
    entity: () => `catalog-draft:${props.draftId}`,
    locale: initialLocale,
    descriptions: () => props.descriptions,
    expectedVersion: () => "draft",
  });
const locales = computed(() => [
  ...new Set([...(availableLocales ?? []), selectedLocale.value]),
]);

function saveDescription() {
  const capture = beginSave();
  if (!capture) return;
  emit("save", capture.locale, capture.draft);
  finishSave(capture, "draft");
}
</script>

<template>
  <div class="d-flex flex-column ga-2">
    <ZASelect
      v-model="selectedLocale"
      :items="locales"
      :label="t('settings.language')"
      :disabled="dirty || saving"
    />
    <ZATextField
      v-model="draft"
      multiline
      :rows="5"
      :label="t('settings.description')"
      :disabled="saving"
    />
    <div class="d-flex flex-wrap ga-2">
      <ZABtn variant="text" :disabled="!dirty" @click="cancel">
        {{ t("common.cancel") }}
      </ZABtn>
      <ZABtn :disabled="!dirty" :loading="saving" @click="saveDescription">
        {{ t("common.save") }}
      </ZABtn>
    </div>
  </div>
</template>
