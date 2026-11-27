<script setup lang="ts">
import { ZAAvatar, ZATooltip } from "@v2/lib";

defineProps<{
  name: string;
  logoPath: string;
}>();
</script>

<template>
  <ZATooltip :text="name" location="bottom">
    <template #activator="{ props: tipProps }">
      <span
        v-bind="tipProps"
        class="r-v2-scan-card__provider-chip"
        :aria-label="name"
      >
        <ZAAvatar :image="logoPath" size="18" rounded="sm" />
        <span class="r-v2-scan-card__provider-chip-label">{{ name }}</span>
      </span>
    </template>
  </ZATooltip>
</template>
