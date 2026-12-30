<script setup lang="ts">
import { ZABtn, ZASelect, ZATextField } from "@v2/lib";
import { useI18n } from "vue-i18n";

const { t } = useI18n();
defineProps<{ loading: boolean }>();
const emit = defineEmits<{ apply: [] }>();
const provider = defineModel<string>("provider", { required: true });
const platform = defineModel<string>("platform", { required: true });
const since = defineModel<string>("since", { required: true });
const until = defineModel<string>("until", { required: true });
const kind = defineModel<string>("kind", { required: true });
const status = defineModel<string>("status", { required: true });
const risk = defineModel<string>("risk", { required: true });
const sort = defineModel<string>("sort", { required: true });
</script>

<template>
  <div class="d-flex flex-wrap ga-2 align-center">
    <ZATextField
      v-model="provider"
      :label="t('scan.section-providers')"
      @keyup.enter="emit('apply')"
    />
    <ZATextField
      v-model="platform"
      :label="t('common.platform')"
      @keyup.enter="emit('apply')"
    />
    <ZATextField
      v-model="since"
      type="datetime-local"
      :label="t('intelligence.start')"
    />
    <ZATextField
      v-model="until"
      type="datetime-local"
      :label="t('intelligence.end')"
    />
    <ZASelect
      v-model="kind"
      :label="t('common.kind')"
      :items="[
        { value: '', title: t('common.all') },
        { value: 'description', title: t('settings.description') },
        { value: 'evidence', title: t('community.evidence') },
        { value: 'provider_collision', title: t('scan.section-providers') },
        {
          value: 'identity_multiplicity',
          title: t('intelligence.ambiguous'),
        },
      ]"
    />
    <ZASelect
      v-model="status"
      :label="t('intelligence.status')"
      :items="[
        { value: '', title: t('common.all') },
        { value: 'unreviewed', title: t('community.status-unreviewed') },
        { value: 'conflicted', title: t('intelligence.conflict') },
        { value: 'confirmed', title: t('intelligence.confirmed') },
        { value: 'not_conflict', title: t('community.review-not-conflict') },
        { value: 'unknown', title: t('intelligence.unavailable') },
      ]"
    />
    <ZASelect
      v-model="risk"
      :label="t('community.risk')"
      :items="[
        { value: '', title: t('common.all') },
        { value: 'potential', title: t('community.risk-potential') },
        { value: 'unknown', title: t('intelligence.unavailable') },
      ]"
    />
    <ZASelect
      v-model="sort"
      :label="t('intelligence.sort')"
      :items="[
        { value: 'oldest', title: `${t('intelligence.date')} ↑` },
        { value: 'newest', title: `${t('intelligence.date')} ↓` },
        { value: 'priority', title: t('community.review-priority') },
      ]"
    />
    <ZABtn :loading="loading" @click="emit('apply')">{{
      t("common.filter")
    }}</ZABtn>
  </div>
</template>
