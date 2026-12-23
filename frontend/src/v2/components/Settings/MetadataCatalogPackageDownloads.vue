<script setup lang="ts">
import { ZABtn } from "@v2/lib";
import { useI18n } from "vue-i18n";

const props = defineProps<{
  manifest: string;
  shards: Record<string, string>;
}>();
const { t } = useI18n();

function downloadFile(name: string, content: string, type: string) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
</script>

<template>
  <div class="d-flex flex-wrap ga-2" aria-live="polite">
    <ZABtn
      size="small"
      @click="downloadFile('manifest.json', props.manifest, 'application/json')"
    >
      {{ t("common.download") }}: manifest.json
    </ZABtn>
    <ZABtn
      v-for="(content, name) in props.shards"
      :key="name"
      size="small"
      @click="downloadFile(name, content, 'application/x-ndjson')"
    >
      {{ t("common.download") }}: {{ name }}
    </ZABtn>
  </div>
</template>
