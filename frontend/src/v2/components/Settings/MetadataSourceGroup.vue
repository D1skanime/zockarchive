<script setup lang="ts">
import { ZABtn, ZATag } from "@v2/lib";
import SettingsSection from "@/v2/components/Settings/SettingsSection.vue";

interface Source {
  name: string;
  subtitle?: string;
  value: string;
  logo: string | null;
  website: string;
  docsUrl: string;
  requiresKey: boolean;
  disabled: boolean;
}

interface StatusInfo {
  tone: "neutral" | "brand" | "success" | "danger" | "warning" | "info";
  icon: string;
  label: string;
}

defineProps<{
  title: string;
  icon: string;
  sources: Source[];
  statusInfo: (source: Source) => StatusInfo;
  isMissing: (source: Source) => boolean;
  getKeyLabel: string;
  websiteLabel: string;
}>();
</script>

<template>
  <SettingsSection :title="title" :icon="icon">
    <div class="r-v2-meta__grid">
      <article
        v-for="source in sources"
        :key="source.value"
        class="r-v2-meta__card"
        :class="{ 'r-v2-meta__card--missing': isMissing(source) }"
      >
        <header class="r-v2-meta__header">
          <div class="r-v2-meta__logo">
            <img v-if="source.logo" :src="source.logo" :alt="source.name" />
          </div>
          <div class="r-v2-meta__head-text">
            <span class="r-v2-meta__name">{{ source.name }}</span>
            <span v-if="source.subtitle" class="r-v2-meta__subtitle">{{
              source.subtitle
            }}</span>
            <ZATag
              :tone="statusInfo(source).tone"
              :prepend-icon="statusInfo(source).icon"
              :text="statusInfo(source).label"
              size="x-small"
            />
          </div>
        </header>
        <div class="r-v2-meta__actions">
          <ZABtn
            v-if="source.requiresKey"
            variant="translucent"
            size="small"
            prepend-icon="mdi-key-variant"
            :href="source.docsUrl"
            target="_blank"
            rel="noopener noreferrer"
            >{{ getKeyLabel }}</ZABtn
          >
          <ZABtn
            variant="text"
            size="small"
            prepend-icon="mdi-open-in-new"
            :href="source.website"
            target="_blank"
            rel="noopener noreferrer"
            >{{ websiteLabel }}</ZABtn
          >
        </div>
      </article>
    </div>
  </SettingsSection>
</template>
