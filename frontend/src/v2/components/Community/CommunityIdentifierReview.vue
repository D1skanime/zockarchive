<script setup lang="ts">
import { ZAAlert, ZABtn, ZATextField } from "@v2/lib";
import { ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type {
  CatalogIdentifierContributionCheck,
  CatalogIdentifierMemberPage,
  CatalogIdentifierReviewInput,
} from "@/__generated__";
import { configApi } from "@/services/api/config";

const props = defineProps<{
  fieldId: number;
  fieldRevision: number;
  canApprove: boolean;
  busy: boolean;
}>();
const emit = defineEmits<{
  approve: [payload: CatalogIdentifierReviewInput];
}>();
const { t } = useI18n();
const check = ref<CatalogIdentifierContributionCheck | null>(null);
const pages = ref<Record<string, CatalogIdentifierMemberPage | undefined>>({});
const rationale = ref("");
const loading = ref(false);
const error = ref(false);
let sequence = 0;
async function load() {
  const request = ++sequence;
  check.value = null;
  pages.value = {};
  rationale.value = "";
  loading.value = true;
  error.value = false;
  try {
    const result = (
      await configApi.get<CatalogIdentifierContributionCheck>(
        `/metadata-catalog/curation/contributions/${props.fieldId}/identifier-check`,
      )
    ).data;
    if (request === sequence && result.field_revision === props.fieldRevision)
      check.value = result;
  } catch {
    if (request === sequence) error.value = true;
  } finally {
    if (request === sequence) loading.value = false;
  }
}
async function members(kind: string, after?: string | null) {
  const current = check.value;
  if (!current) return;
  const fieldId = props.fieldId;
  loading.value = true;
  try {
    const result = (
      await configApi.get<CatalogIdentifierMemberPage>(
        `/metadata-catalog/curation/contributions/${props.fieldId}/identifier-members`,
        {
          params: {
            kind,
            generation_id: current.generation_id,
            field_revision: current.field_revision,
            after: after || undefined,
            limit: 50,
          },
        },
      )
    ).data;
    if (check.value === current && props.fieldId === fieldId)
      pages.value[kind] = result;
  } catch {
    if (check.value === current && props.fieldId === fieldId)
      error.value = true;
  } finally {
    if (check.value === current && props.fieldId === fieldId)
      loading.value = false;
  }
}
function approve() {
  const current = check.value;
  if (
    !current ||
    current.field_revision !== props.fieldRevision ||
    !rationale.value.trim()
  )
    return;
  const provider = current.groups.find(
    (group) => group.kind === "provider_collision",
  );
  const identity = current.groups.find(
    (group) => group.kind === "identity_multiplicity",
  );
  if (!provider || !identity) return;
  emit("approve", {
    generation_id: current.generation_id,
    provider_group_id: provider.group_id,
    provider_group_revision: provider.revision,
    identity_group_id: identity.group_id,
    identity_group_revision: identity.revision,
    rationale: rationale.value.trim(),
  });
}
watch(() => [props.fieldId, props.fieldRevision], load, { immediate: true });
</script>

<template>
  <section class="d-flex flex-column ga-2">
    <h4>{{ t("community.identifier-review") }}</h4>
    <p>{{ t("community.identifier-review-note") }}</p>
    <ZAAlert v-if="error" type="warning">{{
      t("community.identifier-review-unavailable")
    }}</ZAAlert>
    <template v-if="check">
      <strong
        >{{ check.provider }} · {{ check.provider_value }} ·
        {{ check.platform || t("community.package-unknown") }}</strong
      >
      <span v-if="check.context"
        >{{ t("community.identifier-context") }}: {{ check.context }}</span
      >
      <span
        >{{ t("community.package-base-generation") }}:
        {{ check.generation_id }}</span
      >
      <div
        v-for="group in check.groups"
        :key="group.kind"
        class="d-flex flex-column ga-1"
      >
        <strong
          >{{ t(`community.identifier-group-${group.kind}`) }} ·
          {{ group.member_count }} ·
          {{
            t(
              group.conflict
                ? "community.identifier-possible-conflict"
                : "community.identifier-no-conflict",
            )
          }}</strong
        >
        <div
          v-for="member in pages[group.kind]?.items ?? group.members"
          :key="`${member.catalog_id}:${member.provider_value}`"
        >
          {{ member.catalog_id }} · {{ member.provider_value }}
        </div>
        <ZABtn
          v-if="group.member_count"
          size="small"
          variant="text"
          :loading="loading"
          @click="members(group.kind)"
          >{{ t("community.identifier-members") }}</ZABtn
        >
        <ZABtn
          v-if="pages[group.kind]?.next_after"
          size="small"
          variant="text"
          :loading="loading"
          @click="members(group.kind, pages[group.kind]?.next_after)"
          >{{ t("common.next-page") }}</ZABtn
        >
      </div>
      <ZATextField v-model="rationale" :label="t('community.review-reason')" />
      <ZABtn
        v-if="canApprove"
        :disabled="!rationale.trim() || loading"
        :loading="busy"
        @click="approve"
        >{{ t("community.review-approve") }}</ZABtn
      >
    </template>
    <ZABtn v-else variant="text" :loading="loading" @click="load">{{
      t("common.refresh")
    }}</ZABtn>
  </section>
</template>
