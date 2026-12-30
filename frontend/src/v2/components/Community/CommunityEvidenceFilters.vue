<script setup lang="ts">
import { ZABtn, ZASelect, ZATextField } from "@v2/lib";
import { useI18n } from "vue-i18n";

const { t } = useI18n();
defineProps<{ loading: boolean }>();
const emit = defineEmits<{ apply: [] }>();
const catalog = defineModel<string>("catalog", { required: true });
const platform = defineModel<string>("platform", { required: true });
const provider = defineModel<string>("provider", { required: true });
const source = defineModel<string>("source", { required: true });
const language = defineModel<string>("language", { required: true });
const region = defineModel<string>("region", { required: true });
const category = defineModel<string>("category", { required: true });
const state = defineModel<string>("state", { required: true });
const status = defineModel<string>("status", { required: true });
const validity = defineModel<string>("validity", { required: true });
const sort = defineModel<string>("sort", { required: true });
</script>

<template>
  <div class="d-flex flex-wrap ga-2 align-center">
    <ZATextField
      v-model="catalog"
      :label="t('community.catalog')"
      @keyup.enter="emit('apply')"
    />
    <ZATextField
      v-model="platform"
      :label="t('common.platform')"
      @keyup.enter="emit('apply')"
    />
    <ZATextField
      v-model="provider"
      :label="t('scan.section-providers')"
      @keyup.enter="emit('apply')"
    />
    <ZATextField
      v-model="source"
      :label="t('intelligence.origin')"
      @keyup.enter="emit('apply')"
    />
    <ZATextField
      v-model="language"
      :label="t('settings.language')"
      @keyup.enter="emit('apply')"
    />
    <ZATextField
      v-model="region"
      :label="t('platform.region')"
      @keyup.enter="emit('apply')"
    />
    <ZASelect
      v-model="category"
      :label="t('common.kind')"
      :items="[
        { value: '', title: t('common.all') },
        ...[
          'provider_reference',
          'alternative_title',
          'region_context',
          'edition_context',
          'unknown',
        ].map((value) => ({
          value,
          title: t(`community.category-${value}`),
        })),
      ]"
    />
    <ZASelect
      v-model="state"
      :label="t('community.evidence-state')"
      :items="[
        { value: '', title: t('common.all') },
        { value: 'active', title: t('intelligence.active') },
        { value: 'conflicted', title: t('community.status-conflicted') },
        { value: 'tombstoned', title: t('intelligence.revoked') },
      ]"
    />
    <ZASelect
      v-model="status"
      :label="t('intelligence.status')"
      :items="[
        { value: '', title: t('common.all') },
        ...[
          'unreviewed',
          'in_review',
          'approved',
          'rejected',
          'withdrawal_requested',
        ].map((value) => ({ value, title: t(`community.status-${value}`) })),
      ]"
    />
    <ZASelect
      v-model="validity"
      :label="t('community.validity')"
      :items="[
        { value: '', title: t('common.all') },
        ...['valid', 'invalid', 'unknown'].map((value) => ({
          value,
          title: t(`community.validity-${value}`),
        })),
      ]"
    />
    <ZASelect
      v-model="sort"
      :label="t('intelligence.sort')"
      :items="[
        { value: 'id_asc', title: 'ID ↑' },
        { value: 'id_desc', title: 'ID ↓' },
      ]"
    />
    <ZABtn :loading="loading" @click="emit('apply')">{{
      t("common.apply")
    }}</ZABtn>
  </div>
</template>
