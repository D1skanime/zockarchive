<script setup lang="ts">
import { useI18n } from "vue-i18n";

const { t } = useI18n();
</script>

<template>
  <strong>{{ t("rom.download-browser-mode") }}</strong>
  <p>{{ t("rom.download-standard-description") }}</p>
</template>
