<script setup lang="ts">
import { ZAAvatar, ZASwitch, ZATooltip } from "@v2/lib";
import type { HashMatcher } from "@/v2/composables/useScanProviders";

defineProps<{
  matcher: HashMatcher;
  modelValue: boolean;
}>();
const emit = defineEmits<{
  (event: "update:modelValue", value: boolean): void;
}>();
</script>

<template>
  <ZATooltip
    :text="
      matcher.blockedReason
        ? `${matcher.name}: ${matcher.blockedReason}`
        : matcher.name
    "
    location="bottom"
  >
    <template #activator="{ props: tipProps }">
      <div
        v-bind="tipProps"
        class="r-v2-scan-card__matcher"
        :class="{ 'r-v2-scan-card__matcher--off': !matcher.switchEnabled }"
      >
        <ZAAvatar
          :image="matcher.logo"
          size="16"
          rounded="sm"
          class="r-v2-scan-card__matcher-logo"
        />
        <ZASwitch
          :model-value="modelValue"
          :disabled="!matcher.switchEnabled"
          :aria-label="matcher.name"
          @update:model-value="emit('update:modelValue', $event)"
        />
        <span
          v-if="matcher.blockedReason"
          class="r-v2-scan-card__matcher-reason"
        >
          {{ matcher.blockedReason }}
        </span>
      </div>
    </template>
  </ZATooltip>
</template>
