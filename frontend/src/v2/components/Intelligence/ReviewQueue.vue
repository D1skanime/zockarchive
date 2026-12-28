<script setup lang="ts">
import {
  ZAAlert,
  ZABtn,
  ZACard,
  ZACheckbox,
  ZASelect,
  ZASwitch,
  ZATag,
  ZATextField,
} from "@v2/lib";
import { onMounted } from "vue";
import ReviewDetail from "@/v2/components/Intelligence/ReviewDetail.vue";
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
  detail,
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
  createSelection,
  toggleCase,
  selectionAction,
  changePage,
} = useIntelligenceReview();
const canEdit = useCan("rom.edit");
const platforms = storePlatforms();
onMounted(() => {
  if (!platforms.allPlatforms.length) void platforms.fetchPlatforms();
});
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
  <main class="d-flex flex-column ga-4 pa-4">
    <header>
      <h1>{{ t("intelligence.title") }}</h1>
      <p>{{ t("intelligence.subtitle") }}</p>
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
    <ZACard class="pa-4">
      <div class="review-filters">
        <ZATextField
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
        <ZATextField
          v-model="filters.start"
          :label="t('intelligence.start')"
          type="date"
        />
        <ZATextField
          v-model="filters.end"
          :label="t('intelligence.end')"
          type="date"
        />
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
    <div class="d-flex flex-wrap ga-2 align-center">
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
      <ZACard class="pa-4">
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
        <div
          v-for="item in page?.items"
          :key="item.id"
          class="d-flex align-center ga-3 py-3"
        >
          <ZACheckbox
            v-if="selectionReady && canEdit"
            :model-value="membership[item.id] ?? false"
            :aria-label="t('intelligence.choose', { name: item.name })"
            :disabled="busy"
            @update:model-value="(value) => toggleCase(item.id, !!value)"
          />
          <div class="flex-grow-1">
            <strong>{{ item.name }}</strong>
            <p>{{ item.file_name }} · {{ item.platform_name }}</p>
            <ZATag>{{ t(`intelligence.${item.problem_group}`) }}</ZATag>
            <ZATag>{{ t(`intelligence.${item.status}`) }}</ZATag>
            <ZATag v-if="item.reserved">{{ t("intelligence.reserved") }}</ZATag>
            <small
              >{{ t("intelligence.model") }}:
              {{ item.model_version ?? t("intelligence.unavailable") }} ·
              {{ new Date(item.last_observed_at).toLocaleString() }}</small
            >
            <small>
              {{ t("intelligence.observations") }}:
              {{ item.observation_count }}</small
            >
          </div>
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
  .review-layout--split {
    grid-template-columns: minmax(0, 2fr) minmax(280px, 1fr);
    align-items: start;
  }
}
</style>
