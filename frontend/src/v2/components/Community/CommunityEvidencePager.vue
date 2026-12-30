<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { useI18n } from "vue-i18n";

defineProps<{ hasCursor: boolean; hasPrevious: boolean; hasNext: boolean }>();
const emit = defineEmits<{ first: []; previous: []; next: [] }>();
const { t } = useI18n();
</script>

<template>
  <div class="d-flex flex-wrap ga-2">
    <ZABtn
      v-if="hasCursor"
      size="small"
      variant="text"
      @click="emit('first')"
      >{{ t("common.first-page") }}</ZABtn
    >
    <ZABtn
      v-if="hasPrevious"
      size="small"
      variant="text"
      @click="emit('previous')"
      >{{ t("common.previous-page") }}</ZABtn
    >
    <ZABtn v-if="hasNext" size="small" variant="text" @click="emit('next')">{{
      t("common.next-page")
    }}</ZABtn>
  </div>
</template>
