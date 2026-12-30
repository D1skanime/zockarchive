<script setup lang="ts">
import {
  ZAAlert,
  ZABtn,
  ZACard,
  ZACheckbox,
  ZASelect,
  ZAPlatformIcon,
  ZASwitch,
  ZATag,
  ZATextField,
} from "@v2/lib";
import type { Emitter } from "mitt";
import { computed, inject, onBeforeUnmount, onMounted } from "vue";
import type { Events } from "@/types/emitter";
import LearningFeedback from "@/v2/components/Intelligence/LearningFeedback.vue";
import ReviewDetail from "@/v2/components/Intelligence/ReviewDetail.vue";
import {
  filenameRegion,
  reviewTitle,
} from "@/v2/components/Intelligence/reviewPresentation";
import PlatformSelect from "@/v2/components/shared/PlatformSelect.vue";
import { useCan } from "@/v2/composables/useCan";
import { useIntelligenceReview } from "@/v2/composables/useIntelligenceReview";
import storePlatforms from "@/v2/data/adapters/legacy/stores/platforms";

const {
  t,
  filters,
  sort,
  pageSize,
  offset,
  page,
  openTotal,
  detail,
  feedback,
  selection,
  membership,
  mode,
  preview,
  listOnly,
  loading,
  busy,
  error,
  selectionReady,
  loadPage,
  openCase,
  refreshDetail,
  matched,
  createSelection,
  toggleCase,
  selectionAction,
  changePage,
} = useIntelligenceReview();
const canEdit = useCan("rom.edit");
const platforms = storePlatforms();
const emitter = inject<Emitter<Events>>("emitter");
const onMatched = (romId: number) => void matched(romId);
onMounted(() => {
  if (!platforms.allPlatforms.length) void platforms.fetchPlatforms();
  emitter?.on("intelligenceRomMatched", onMatched);
});
onBeforeUnmount(() => emitter?.off("intelligenceRomMatched", onMatched));
const activeFilters = computed(
  () => Object.values(filters).filter(Boolean).length,
);
const filterLabels = computed(() =>
  [
    filters.search && `${t("intelligence.search")}: ${filters.search}`,
    filters.platform_id &&
      `${t("intelligence.platform")}: ${platforms.get(filters.platform_id)?.name ?? filters.platform_id}`,
    filters.start && `${t("intelligence.start")}: ${filters.start}`,
    filters.end && `${t("intelligence.end")}: ${filters.end}`,
    filters.status &&
      `${t("intelligence.status")}: ${t(`intelligence.${filters.status}`)}`,
    filters.group &&
      `${t("intelligence.group")}: ${t(`intelligence.${filters.group}`)}`,
    filters.model_version &&
      `${t("intelligence.model")}: ${filters.model_version}`,
    filters.last_scan && t("intelligence.last-scan"),
  ].filter(Boolean),
);
const statuses = [
  "open",
  "uncertain",
  "conflict",
  "confirmed",
  "revoked",
  "recognized",
] as const;
</script>

<template>
  <main class="review-queue d-flex flex-column ga-4 pa-4">
    <header>
      <h1>{{ t("intelligence.title") }}</h1>
      <p>{{ t("intelligence.subtitle") }}</p>
      <p v-if="openTotal !== null">
        {{ t("intelligence.open-count", { count: openTotal }) }} ·
        {{ t("intelligence.active-filters", { count: activeFilters }) }}
      </p>
      <p v-if="filterLabels.length">{{ filterLabels.join(" · ") }}</p>
    </header>
    <nav class="d-flex flex-wrap ga-2" :aria-label="t('intelligence.title')">
      <ZABtn variant="flat">{{ t("intelligence.queue") }}</ZABtn>
      <ZABtn disabled :title="t('intelligence.later')">{{
        t("intelligence.scan-history")
      }}</ZABtn>
      <ZABtn disabled :title="t('intelligence.later')">{{
        t("intelligence.quality")
      }}</ZABtn>
      <ZABtn disabled :title="t('intelligence.later')">{{
        t("intelligence.training")
      }}</ZABtn>
    </nav>
    <ZAAlert v-if="page && !page.authority_current" type="warning">{{
      t("intelligence.stale")
    }}</ZAAlert>
    <ZAAlert v-if="page?.missing_diagnostics" type="warning">{{
      t("intelligence.missing", { count: page.missing_diagnostics })
    }}</ZAAlert>
    <ZACard class="pa-4 review-surface">
      <div class="review-filters">
        <ZATextField
          class="review-search"
          v-model="filters.search"
          :label="t('intelligence.search')"
          clearable
          prepend-inner-icon="mdi-magnify"
        />
        <PlatformSelect
          v-model="filters.platform_id"
          :items="platforms.allPlatforms"
          :label="t('intelligence.platform')"
          clearable
          searchable
        />
        <div>
          <label for="review-date-from">{{ t("intelligence.start") }}</label>
          <ZATextField
            id="review-date-from"
            v-model="filters.start"
            :aria-label="t('intelligence.start')"
            type="date"
          />
        </div>
        <div>
          <label for="review-date-to">{{ t("intelligence.end") }}</label>
          <ZATextField
            id="review-date-to"
            v-model="filters.end"
            :aria-label="t('intelligence.end')"
            type="date"
          />
        </div>
        <ZATextField
          v-model="filters.model_version"
          :label="t('intelligence.model')"
          clearable
        />
        <ZASelect
          v-model="filters.status"
          :label="t('intelligence.status')"
          clearable
          :items="
            statuses.map((value) => ({
              value,
              title: t(`intelligence.${value}`),
            }))
          "
        />
        <ZASelect
          v-model="sort"
          :label="t('intelligence.sort')"
          :items="[
            { value: 'priority', title: t('intelligence.priority') },
            { value: 'date', title: t('intelligence.date') },
          ]"
        />
        <ZASelect
          v-model="pageSize"
          :label="t('intelligence.page-size')"
          :items="[50, 100]"
        />
      </div>
      <ZASwitch
        :model-value="!!filters.last_scan"
        :label="t('intelligence.last-scan')"
        @update:model-value="(value) => (filters.last_scan = value)"
      />
      <div
        class="d-flex flex-wrap ga-2 pt-3"
        :aria-label="t('intelligence.group')"
      >
        <ZABtn
          size="small"
          :variant="!filters.group ? 'flat' : 'text'"
          @click="filters.group = null"
          >{{ t("intelligence.all") }}</ZABtn
        >
        <ZABtn
          v-for="group in page?.groups"
          :key="group.code"
          size="small"
          :variant="filters.group === group.code ? 'flat' : 'text'"
          @click="filters.group = group.code"
          >{{ t(`intelligence.${group.code}`) }} · {{ group.count }}</ZABtn
        >
      </div>
    </ZACard>
    <div class="d-flex flex-wrap ga-1 align-center review-actions">
      <ZABtn :variant="listOnly ? 'text' : 'flat'" @click="listOnly = false">{{
        t("intelligence.split")
      }}</ZABtn>
      <ZABtn :variant="listOnly ? 'flat' : 'text'" @click="listOnly = true">{{
        t("intelligence.list-only")
      }}</ZABtn>
      <ZABtn variant="text" :disabled="loading" @click="refreshDetail">{{
        t("intelligence.refresh")
      }}</ZABtn>
      <ZABtn
        v-if="canEdit"
        :disabled="busy"
        @click="createSelection('filtered')"
        >{{ t("intelligence.select-all") }}</ZABtn
      >
      <ZABtn
        v-if="canEdit"
        :disabled="busy"
        @click="createSelection('explicit')"
        >{{ t("intelligence.select-individual") }}</ZABtn
      >
      <span v-if="selection">{{
        t("intelligence.selected-count", { count: selection.selected_count })
      }}</span>
      <ZABtn
        v-if="selectionReady"
        :disabled="busy || !selection?.selected_count"
        @click="selectionAction('preview')"
        >{{ t("intelligence.preview") }}</ZABtn
      >
      <ZABtn
        v-if="preview"
        :disabled="busy || !preview.selected_count"
        @click="selectionAction('confirm')"
        >{{ t("intelligence.confirm") }}</ZABtn
      >
      <ZABtn
        v-if="selection && ['complete', 'conflict'].includes(selection.state)"
        :disabled="busy"
        @click="selectionAction('undo')"
        >{{ t("intelligence.undo") }}</ZABtn
      >
    </div>
    <LearningFeedback v-if="feedback" :detail="feedback" />
    <ZAAlert
      v-if="
        selection &&
        ['building', 'queued', 'undo_queued'].includes(selection.state)
      "
      type="info"
      >{{ t("intelligence.selection-building") }}</ZAAlert
    >
    <ZAAlert v-if="selection?.state === 'conflict'" type="warning">{{
      t("intelligence.selection-changed")
    }}</ZAAlert>
    <ZAAlert
      v-if="selection && ['complete', 'conflict'].includes(selection.state)"
      type="info"
      >{{
        t("intelligence.result", {
          processed: selection.processed_count,
          conflicts: selection.conflict_count,
        })
      }}</ZAAlert
    >
    <ZAAlert v-if="selection?.state === 'undone'" type="info">{{
      t("intelligence.undo-result", { conflicts: selection.conflict_count })
    }}</ZAAlert>
    <ZACard v-if="preview" class="pa-4">
      <h2>{{ t("intelligence.preview") }}</h2>
      <p>{{ t("intelligence.confirm-body") }}</p>
      <p>
        {{
          t("intelligence.selected-count", { count: preview.selected_count })
        }}
      </p>
      <ul>
        <li v-for="item in preview.preview" :key="item.id">{{ item.name }}</li>
      </ul>
    </ZACard>
    <div class="review-layout" :class="{ 'review-layout--split': !listOnly }">
      <ZACard class="pa-4 review-surface">
        <h2>
          {{ t("intelligence.queue") }}
          <span v-if="page">({{ page.total }})</span>
        </h2>
        <ZAAlert v-if="error" type="error"
          >{{ t("intelligence.load-error") }}
          <ZABtn @click="loadPage">{{ t("common.try-again") }}</ZABtn></ZAAlert
        >
        <p v-else-if="loading">{{ t("common.loading") }}</p>
        <p v-else-if="!page?.items.length">{{ t("common.no-results") }}</p>
        <div class="d-flex ga-3 font-weight-bold" aria-hidden="true">
          <span class="flex-grow-1">{{ t("intelligence.game") }}</span>
          <span>{{ t("intelligence.problem") }}</span>
          <span>{{ t("intelligence.observations") }}</span>
        </div>
        <div
          v-for="item in page?.items"
          :key="item.id"
          class="d-flex flex-wrap align-center ga-3 py-3"
        >
          <ZACheckbox
            v-if="selectionReady && canEdit"
            :model-value="membership[item.id] ?? false"
            :aria-label="t('intelligence.choose', { name: item.name })"
            :disabled="busy"
            @update:model-value="(value) => toggleCase(item.id, !!value)"
          />
          <div class="review-game flex-grow-1">
            <strong>{{ reviewTitle(item.name, item.file_name) }}</strong
            ><small
              v-if="reviewTitle(item.name, item.file_name) === item.file_name"
            >
              · {{ t("intelligence.filename") }}</small
            >
            <small v-else-if="item.name === item.file_name">
              · {{ t("intelligence.title-from-filename") }}</small
            >
            <div class="d-flex align-center ga-1">
              <ZAPlatformIcon
                :slug="platforms.get(item.platform_id)?.slug"
                :size="20"
                :show-tooltip="false"
              />
              <span>{{ item.platform_name }}</span>
              <span v-if="filenameRegion(item.file_name)">
                · {{ t("intelligence.filename-region") }}:
                {{ filenameRegion(item.file_name) }}</span
              >
            </div>
            <p v-if="reviewTitle(item.name, item.file_name) !== item.file_name">
              <small
                >{{ t("intelligence.filename") }}: {{ item.file_name }}</small
              >
            </p>
          </div>
          <div>
            <ZATag>{{
              t(
                `intelligence.${item.status === "confirmed" ? item.status : item.problem_group}`,
              )
            }}</ZATag>
            <ZATag v-if="item.reserved">{{ t("intelligence.reserved") }}</ZATag>
          </div>
          <span>{{ item.observation_count }}</span>
          <ZABtn size="small" @click="openCase(item.id)">{{
            t("intelligence.details")
          }}</ZABtn>
        </div>
        <div class="d-flex flex-wrap justify-end align-center ga-2 pt-3">
          <ZABtn
            size="small"
            :disabled="loading || offset === 0"
            @click="changePage(offset - pageSize)"
            >{{ t("common.previous-page") }}</ZABtn
          >
          <span>{{
            t("intelligence.page", { page: Math.floor(offset / pageSize) + 1 })
          }}</span>
          <ZABtn
            size="small"
            :disabled="
              loading || !page || offset + page.items.length >= page.total
            "
            @click="changePage(offset + pageSize)"
            >{{ t("common.next-page") }}</ZABtn
          >
        </div>
      </ZACard>
      <ReviewDetail
        v-if="!listOnly"
        :detail="detail"
        @refresh="refreshDetail"
        @history="(value) => detail && openCase(detail.case.id, value)"
      />
    </div>
  </main>
</template>

<style scoped>
.review-queue {
  color: var(--r-color-fg);
}
.review-surface {
  background:
    linear-gradient(var(--r-color-glass-tint), var(--r-color-glass-tint)),
    var(--r-color-bg-elevated);
}
.review-game {
  min-width: min(100%, 180px);
  overflow-wrap: anywhere;
}
.review-game strong {
  font-size: var(--r-font-size-lg);
}
.review-actions :deep(button) {
  min-height: 32px;
}
.review-filters {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 180px), 1fr));
  gap: 12px;
}
.review-layout {
  display: grid;
  gap: 16px;
}
@media (min-width: 960px) {
  .review-search {
    grid-column: span 2;
  }
  .review-layout--split {
    grid-template-columns: minmax(0, 2fr) minmax(280px, 1fr);
    align-items: start;
  }
}
</style>
