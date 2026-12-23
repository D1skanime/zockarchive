<script setup lang="ts">
// prettier-ignore
import { ZABtn, ZAImg, ZAMenu, ZAMenuItem, ZATabNav, ZATag } from "@v2/lib";
import type { Emitter } from "mitt";
import { getActivePinia } from "pinia";
import { computed, inject, ref } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type { DetailedRomSchema, PcComponentSchema } from "@/__generated__";
import { ROUTES } from "@/plugins/router";
import type { Events } from "@/types/emitter";
import { FRONTEND_RESOURCES_PATH } from "@/utils";
import PcComponents from "@/v2/components/GameDetails/PcComponents.vue";
import PcDlcFiles from "@/v2/components/GameDetails/PcDlcFiles.vue";
import PcDlcMediaTab from "@/v2/components/GameDetails/PcDlcMediaTab.vue";
import PcDlcNotesTab from "@/v2/components/GameDetails/PcDlcNotesTab.vue";
import PcDlcOverview from "@/v2/components/GameDetails/PcDlcOverview.vue";
import { resolvePcDlcCoverPresentation } from "@/v2/components/GameDetails/pcDlcMediaPresentation";
import { usePcDlcPrimaryTabSync } from "@/v2/components/GameDetails/pcDlcPrimaryTabSync";
import { useCan } from "@/v2/composables/useCan";

defineOptions({ inheritAttrs: false });

const props = defineProps<{
  parent: DetailedRomSchema;
  component: PcComponentSchema;
  refresh: () => Promise<boolean>;
}>();
const emit = defineEmits<{ (event: "refresh"): void }>();

const { t, locale } = useI18n();
const route = useRoute();
const router = useRouter();
const emitter = inject<Emitter<Events>>("emitter");
const editPermission = getActivePinia()
  ? useCan("rom.edit", {
      kind: "rom",
      get id() {
        return props.parent.id;
      },
    })
  : null;
const canEdit = computed(() => editPermission?.value ?? false);
const validTabs = [
  "overview",
  "pc-components",
  "media",
  "files",
  "notes",
] as const;
type DlcTab = (typeof validTabs)[number];
const tab = ref<DlcTab>(
  validTabs.includes(route.query.tab as DlcTab)
    ? (route.query.tab as DlcTab)
    : "overview",
);
const tabs = computed(() => [
  { id: "overview", label: t("rom.tab-overview") },
  { id: "pc-components", label: t("rom.game-downloads") },
  { id: "media", label: t("rom.media") },
  { id: "files", label: t("rom.tab-files") },
  { id: "notes", label: t("rom.tab-notes") },
]);

const { selectTab } = usePcDlcPrimaryTabSync(tab, validTabs, route, router);

const title = computed(
  () =>
    props.component.component_metadata?.name ??
    t("rom.pc-dlc-fallback-title", {
      relativePath: props.component.relative_path,
    }),
);
const coverPresentation = computed(() =>
  resolvePcDlcCoverPresentation(
    props.component,
    props.parent.id,
    FRONTEND_RESOURCES_PATH,
  ),
);

function openCoverSearch() {
  openMatcher();
}

function openMatcher() {
  emitter?.emit("showPcMatchRomDialog", {
    target: {
      kind: "component",
      romId: props.parent.id,
      componentId: props.component.id,
      componentKind: "dlc",
      label: title.value,
    },
    refresh: () => emit("refresh"),
  });
}
function showMedia() {
  selectTab("media");
}
</script>

<template>
  <main class="r-v2-det pc-dlc-detail">
    <div class="r-v2-det__body">
      <aside class="pc-dlc-detail__cover-column">
        <ZABtn
          class="pc-dlc-detail__back"
          :to="{ name: ROUTES.ROM, params: { rom: parent.id } }"
          variant="text"
        >
          {{ t("rom.pc-dlc-back-to-game", { game: parent.name ?? "" }) }}
        </ZABtn>
        <ZAImg
          v-if="coverPresentation"
          class="pc-dlc-detail__cover"
          :src="coverPresentation.source"
          :alt="title"
          width="240"
          height="324"
          cover
        />
        <div
          v-else
          data-testid="pc-dlc-cover-placeholder"
          class="pc-dlc-detail__cover pc-dlc-detail__cover--placeholder"
          role="img"
          :aria-label="title"
        />
      </aside>

      <div class="r-v2-det__info">
        <section class="pc-dlc-detail__hero">
          <div class="pc-dlc-detail__title-row">
            <h1 class="pc-dlc-detail__title">{{ title }}</h1>
            <ZATag :text="t('rom.category-dlc')" tone="brand" />
          </div>
        </section>

        <div class="pc-dlc-detail__tab-bar">
          <ZATabNav
            :model-value="tab"
            :items="tabs"
            class="r-v2-det__tabs"
            @update:model-value="selectTab"
          />
          <ZAMenu location="bottom end">
            <template #activator="{ props: menuProps }">
              <ZABtn
                v-bind="menuProps"
                icon="mdi-dots-vertical"
                :aria-label="t('common.actions')"
              />
            </template>
            <ZAMenuItem
              v-if="canEdit"
              data-testid="pc-dlc-cover-search"
              :label="t('rom.search-cover')"
              icon="mdi-image-search-outline"
              @click="openCoverSearch"
            />
            <ZAMenuItem
              :label="t('rom.pc-find-metadata')"
              icon="mdi-magnify"
              @click="openMatcher"
            />
            <ZAMenuItem
              :label="t('rom.artwork')"
              icon="mdi-image-plus-outline"
              @click="showMedia"
            />
            <ZAMenuItem
              :label="t('rom.download')"
              icon="mdi-download"
              @click="selectTab('pc-components')"
            />
          </ZAMenu>
        </div>

        <div class="r-v2-det__panel">
          <PcDlcOverview
            v-if="tab === 'overview'"
            :parent="parent"
            :component="component"
            :can-edit="canEdit"
            @refresh="emit('refresh')"
          />

          <PcComponents
            v-if="tab === 'pc-components'"
            :components="[component]"
            :rom-id="parent.id"
            :parent-name="parent.name ?? title"
            archive-sets-state="ready"
            :refresh="async () => emit('refresh')"
          />
          <PcDlcFiles
            v-if="tab === 'files'"
            :rom-id="parent.id"
            :component="component"
          />
          <PcDlcMediaTab
            v-if="tab === 'media'"
            :rom-id="parent.id"
            :component="component"
            :refresh="refresh"
          />
          <PcDlcNotesTab
            v-if="tab === 'notes'"
            :rom-id="parent.id"
            :component="component"
            @refresh="emit('refresh')"
          />
        </div>
      </div>
    </div>
  </main>
</template>

<style scoped>
.pc-dlc-detail {
  height: calc(100vh - var(--r-nav-h));
  display: flex;
  flex-direction: column;
  padding-top: 20px;
}

.pc-dlc-detail .r-v2-det__body {
  flex: 1;
  display: flex;
  align-items: stretch;
  padding: 0 var(--r-row-pad) 32px;
  gap: 52px;
  min-height: 0;
  max-width: var(--r-page-max-w);
  width: 100%;
  margin: 0 auto;
}

.pc-dlc-detail .r-v2-det__info {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.pc-dlc-detail .r-v2-det__tabs {
  margin: 14px 0 16px;
}

.pc-dlc-detail .r-v2-det__panel {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: var(--r-color-border-strong) transparent;
  margin-top: 10px;
  padding-right: 6px;
}

.pc-dlc-detail__cover-column {
  width: 240px;
  min-width: 0;
  flex-shrink: 0;
  align-self: flex-start;
  display: flex;
  flex-direction: column;
  gap: var(--r-space-3);
}

.pc-dlc-detail__back {
  align-self: flex-start;
  width: 100%;
  max-width: 100%;
  min-width: 0;
  min-height: var(--r-touch-target);
  justify-content: flex-start;
  overflow: hidden;
}
.pc-dlc-detail__back :deep(.r-btn__content),
.pc-dlc-detail__back :deep(.r-btn__label) {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pc-dlc-detail__tab-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--r-space-3);
}

.pc-dlc-detail__hero {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--r-space-4);
}

.pc-dlc-detail__title-row {
  display: flex;
  align-items: baseline;
  gap: var(--r-space-3);
  min-width: 0;
}

.pc-dlc-detail__cover {
  width: 240px;
  height: 324px;
  border-radius: var(--r-radius-lg);
}

.pc-dlc-detail__cover--placeholder {
  background: var(--r-color-cover-placeholder);
  border: 1px solid var(--r-color-border);
}

.pc-dlc-detail__title {
  margin: 0;
  min-width: 0;
  color: var(--r-color-fg);
  font-size: var(--r-font-size-3xl);
  font-weight: var(--r-font-weight-semibold);
  line-height: var(--r-line-height-tight);
  overflow-wrap: anywhere;
}

html[data-bp~="sm-and-down"] .pc-dlc-detail {
  height: auto;
  padding-top: 8px;
}

html[data-bp~="sm-and-down"] .pc-dlc-detail .r-v2-det__body {
  flex: none;
  flex-direction: column;
  gap: 14px;
  padding: 8px var(--r-row-pad) 16px;
}

html[data-bp~="sm-and-down"] .pc-dlc-detail .r-v2-det__info,
html[data-bp~="sm-and-down"] .pc-dlc-detail .r-v2-det__panel {
  flex: none;
  min-height: 0;
}

html[data-bp~="sm-and-down"] .pc-dlc-detail .r-v2-det__panel {
  overflow: visible;
  padding-right: 0;
}

html[data-bp~="sm-and-down"] .pc-dlc-detail__cover-column {
  align-self: center;
}
</style>
