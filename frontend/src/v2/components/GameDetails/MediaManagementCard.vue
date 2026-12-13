<script setup lang="ts">
import { ZABtn, ZACard } from "@v2/lib";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";

const props = defineProps<{
  url: string;
  label: string;
  newlyUploaded?: boolean;
  imageLoading?: "eager" | "lazy";
  mimeType?: string;
  previewFit?: "cover" | "contain";
}>();
const emit = defineEmits<{ preview: [] }>();
const { t } = useI18n();
const failed = ref(false);
watch(
  () => props.url,
  () => {
    failed.value = false;
  },
);
</script>
<template>
  <article
    class="za-shot"
    :class="{
      'za-shot--new': newlyUploaded,
      'za-shot--contain': previewFit === 'contain',
    }"
  >
    <ZACard
      class="za-shot__surface"
      :variant="newlyUploaded ? 'outlined' : 'flat'"
      :color="newlyUploaded ? 'primary' : undefined"
    >
      <ZABtn
        variant="plain"
        class="za-shot__preview"
        data-preview
        :aria-label="label"
        @click="emit('preview')"
      >
        <span v-if="failed" class="za-shot__fallback">{{
          t("rom.screenshots-preview-unavailable")
        }}</span>
        <video
          v-if="mimeType === 'video/webm'"
          :src="url"
          muted
          loop
          autoplay
          playsinline
          :aria-label="label"
          @error="failed = true"
        />
        <img
          v-else
          :src="url"
          :alt="label"
          :loading="imageLoading ?? 'lazy'"
          @error="failed = true"
        />
      </ZABtn>
      <div class="za-shot__body d-flex flex-column"><slot /></div>
    </ZACard>
  </article>
</template>
<style scoped src="./mediaManagementCard.css" />
