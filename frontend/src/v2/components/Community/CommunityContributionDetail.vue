<script setup lang="ts">
import { ZABtn, ZATextField } from "@v2/lib";
import { storeToRefs } from "pinia";
import { useI18n } from "vue-i18n";
import type {
  CatalogContributionDetail,
  CatalogContributionHistory,
  CatalogIdentifierReviewInput,
} from "@/__generated__";
import CommunityIdentifierReview from "@/v2/components/Community/CommunityIdentifierReview.vue";
import storeAuth from "@/v2/data/adapters/legacy/stores/auth";

type ReviewAction =
  | "start_review"
  | "approve"
  | "request_changes"
  | "reject"
  | "mark_conflict"
  | "resolve_conflict";
defineProps<{
  detail: CatalogContributionDetail;
  history: CatalogContributionHistory | null;
  loading: boolean;
  reason: string;
}>();
const emit = defineEmits<{
  close: [];
  "next-history": [];
  "update:reason": [value: string];
  review: [action: ReviewAction, label: string];
  "review-identifier": [payload: CatalogIdentifierReviewInput];
}>();
const { t } = useI18n();
const { scopes } = storeToRefs(storeAuth());
function review(action: ReviewAction, label: string) {
  emit("review", action, label);
}
</script>

<template>
  <div class="d-flex flex-column ga-2">
    <h3>{{ t("common.details") }} · {{ detail.field }}</h3>
    <p>
      {{ detail.catalog_id }} · {{ detail.revision }} ·
      {{ t(`community.status-${detail.review_status}`) }}
    </p>
    <p>
      {{ t("community.current-value") }}:
      {{
        detail.comparison_available
          ? detail.current_value
          : t("intelligence.unavailable")
      }}
    </p>
    <p>
      {{ t("community.proposed-value") }}:
      {{ detail.proposed_value ?? t("intelligence.unavailable") }}
    </p>
    <p>
      {{
        t(
          detail.rights_confirmed
            ? "community.rights-confirmed"
            : "community.rights-unconfirmed",
        )
      }}
    </p>
    <p v-if="detail.field === 'learning_evidence'">
      {{
        t(
          detail.public_context_confirmed
            ? "community.public-context-confirmed"
            : "community.public-context-unconfirmed",
        )
      }}
    </p>
    <p v-for="(value, key) in detail.provenance" :key="key">
      {{ t("intelligence.origin") }} · {{ key }}: {{ value }}
    </p>
    <h4>{{ t("intelligence.history") }}</h4>
    <p v-for="event in history?.items" :key="event.revision">
      {{ event.revision }} · {{ event.action }} ·
      {{ event.actor_id ?? t("intelligence.unavailable") }} ·
      {{ event.created_at }} · {{ event.reason }}
      <span v-if="event.identifier_decision">
        · {{ t("community.package-base-generation") }}
        {{ event.identifier_decision.generation_id }} ·
        {{ t("community.identifier-group-provider_collision") }}
        {{
          event.identifier_decision.provider_group_revision ??
          t("community.package-unknown")
        }}
        · {{ t("community.identifier-group-identity_multiplicity") }}
        {{
          event.identifier_decision.identity_group_revision ??
          t("community.package-unknown")
        }}</span
      >
      <span
        v-if="
          detail.field === 'learning_evidence' &&
          event.previous_public_context_confirmed !== null &&
          event.previous_public_context_confirmed !== undefined
        "
      >
        ·
        {{
          t(
            event.previous_public_context_confirmed
              ? "community.previous-public-context-confirmed"
              : "community.previous-public-context-unconfirmed",
          )
        }}</span
      >
    </p>
    <ZABtn
      v-if="history?.next_after_revision"
      size="small"
      variant="text"
      @click="emit('next-history')"
      >{{ t("common.next-page") }}</ZABtn
    >
    <CommunityIdentifierReview
      v-if="detail.field === 'identifiers'"
      :field-id="detail.id"
      :field-revision="detail.revision"
      :can-approve="
        scopes.includes('users.write') &&
        detail.rights_confirmed &&
        ['draft', 'in_review', 'revision_requested'].includes(
          detail.review_status,
        )
      "
      :busy="loading"
      @approve="emit('review-identifier', $event)"
    />
    <div v-if="scopes.includes('users.write')" class="d-flex flex-wrap ga-2">
      <template
        v-if="
          ['draft', 'in_review', 'revision_requested'].includes(
            detail.review_status,
          )
        "
      >
        <ZABtn
          v-if="detail.review_status !== 'in_review'"
          size="small"
          :loading="loading"
          @click="review('start_review', t('community.review-start'))"
          >{{ t("community.review-start") }}</ZABtn
        >
        <ZABtn
          v-if="detail.field !== 'identifiers' && detail.rights_confirmed"
          size="small"
          :loading="loading"
          @click="review('approve', t('community.review-approve'))"
          >{{ t("community.review-approve") }}</ZABtn
        >
        <ZABtn
          v-if="detail.review_status !== 'revision_requested'"
          size="small"
          :loading="loading"
          @click="review('request_changes', t('community.review-changes'))"
          >{{ t("community.review-changes") }}</ZABtn
        >
        <ZABtn
          size="small"
          :loading="loading"
          @click="review('reject', t('community.review-reject'))"
          >{{ t("community.review-reject") }}</ZABtn
        >
      </template>
    </div>
    <div
      v-if="
        scopes.includes('users.write') &&
        (detail.review_status === 'conflicted' ||
          (detail.field === 'description' &&
            detail.comparison_available &&
            detail.current_value !== detail.proposed_value &&
            ['draft', 'in_review', 'revision_requested'].includes(
              detail.review_status,
            )))
      "
      class="d-flex flex-wrap ga-2"
    >
      <ZATextField
        :model-value="reason"
        @update:model-value="emit('update:reason', $event)"
        :label="t('community.review-reason')"
      />
      <ZABtn
        v-if="detail.review_status === 'conflicted'"
        :disabled="!reason.trim()"
        :loading="loading"
        @click="review('resolve_conflict', t('community.review-resolve'))"
        >{{ t("community.review-resolve") }}</ZABtn
      >
      <ZABtn
        v-else
        :disabled="!reason.trim()"
        :loading="loading"
        @click="review('mark_conflict', t('community.review-mark'))"
        >{{ t("community.review-mark") }}</ZABtn
      >
    </div>
    <ZABtn variant="text" @click="emit('close')">{{ t("common.close") }}</ZABtn>
  </div>
</template>
