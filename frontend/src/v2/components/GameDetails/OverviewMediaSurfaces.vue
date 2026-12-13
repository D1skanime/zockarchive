<script setup lang="ts">
import { ZABtn, ZAIcon } from "@v2/lib";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import ScreenshotsTab from "@/v2/components/GameDetails/ScreenshotsTab.vue";

const props = defineProps<{
  screenshots: string[];
  videos: Array<{ key: string; url: string }>;
  youtubeVideoId: string | null;
}>();

const { t } = useI18n();
const ownedScreenshots = computed(() =>
  props.screenshots.filter((url) => url.startsWith("/api/roms/")),
);
const youtubeVideoIdValid = computed(() =>
  Boolean(
    props.youtubeVideoId && /^[A-Za-z0-9_-]{11}$/.test(props.youtubeVideoId),
  ),
);
const youtubeEmbedUrl = computed(() =>
  youtubeVideoIdValid.value
    ? `https://www.youtube-nocookie.com/embed/${props.youtubeVideoId}`
    : null,
);
</script>

<template>
  <div v-if="ownedScreenshots.length" class="overview-media-surfaces__section">
    <h4 class="overview-media-surfaces__heading">
      <ZAIcon icon="mdi-image-multiple-outline" size="14" />
      {{ t("rom.screenshots") }}
    </h4>
    <ScreenshotsTab
      :screenshots="ownedScreenshots.map((url) => ({ url }))"
      layout="overview"
    />
  </div>

  <div v-if="videos.length" class="overview-media-surfaces__section">
    <h4 class="overview-media-surfaces__heading">
      <ZAIcon icon="mdi-play-circle-outline" size="14" />
      {{ t("rom.media-video") }}
    </h4>
    <div class="overview-media-surfaces__videos">
      <!-- Scraped preview clips ship no caption track. -->
      <!-- eslint-disable-next-line vuejs-accessibility/media-has-caption -->
      <video
        v-for="video in videos"
        :key="video.key"
        class="overview-media-surfaces__video"
        :src="video.url"
        controls
        preload="metadata"
      />
    </div>
  </div>

  <div v-if="youtubeVideoId" class="overview-media-surfaces__section">
    <h4 class="overview-media-surfaces__heading">
      <ZAIcon icon="mdi-youtube" size="14" />
      {{ t("rom.youtube-preview") }}
    </h4>
    <div v-if="youtubeEmbedUrl" class="overview-media-surfaces__youtube">
      <div class="overview-media-surfaces__youtube-frame">
        <iframe
          :src="youtubeEmbedUrl"
          :title="t('rom.youtube-preview')"
          loading="lazy"
          allow="
            accelerometer;
            autoplay;
            clipboard-write;
            encrypted-media;
            gyroscope;
            picture-in-picture;
            web-share;
          "
          allowfullscreen
        />
      </div>
      <a
        class="overview-media-surfaces__youtube-link"
        :href="`https://www.youtube.com/watch?v=${youtubeVideoId}`"
        target="_blank"
        rel="noopener noreferrer"
      >
        {{ t("rom.youtube-open-external") }}
      </a>
    </div>
    <p v-else class="overview-media-surfaces__muted">
      {{ t("rom.youtube-invalid") }}
    </p>
  </div>
</template>

<style scoped>
.overview-media-surfaces__section,
.overview-media-surfaces__youtube {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.overview-media-surfaces__heading {
  margin: 0;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  font-weight: var(--r-font-weight-bold);
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--r-color-fg-faint);
}

.overview-media-surfaces__videos {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 12px;
}

.overview-media-surfaces__video {
  width: 100%;
  aspect-ratio: 16 / 9;
  object-fit: contain;
  border: 1px solid var(--r-color-border);
  border-radius: var(--r-radius-md);
  background: var(--r-color-cover-placeholder);
}

.overview-media-surfaces__youtube {
  max-width: 860px;
  gap: 6px;
}

.overview-media-surfaces__youtube-frame {
  width: 100%;
  aspect-ratio: 16 / 9;
  overflow: hidden;
  border: 1px solid var(--r-color-border);
  border-radius: var(--r-radius-md);
  background: var(--r-color-cover-placeholder);
}

.overview-media-surfaces__youtube-frame iframe {
  width: 100%;
  height: 100%;
  border: 0;
}

.overview-media-surfaces__youtube-link {
  align-self: flex-start;
  color: var(--r-color-fg-muted);
  font-size: 12px;
  text-decoration: underline;
  text-underline-offset: 2px;
}

.overview-media-surfaces__muted {
  color: var(--r-color-fg-faint);
  font-style: italic;
}
</style>
