<script setup lang="ts">
import { ZABtn, ZATextField } from "@v2/lib";
import { storeToRefs } from "pinia";
import { useI18n } from "vue-i18n";
import type {
  CatalogEvidenceItem,
  CatalogEvidenceReviewHistory,
  CatalogEvidenceWithdrawalHistory,
} from "@/__generated__";
import CommunityWithdrawalPreview from "@/v2/components/Community/CommunityWithdrawalPreview.vue";
import storeAuth from "@/v2/data/adapters/legacy/stores/auth";

type ReviewStatus =
  "in_review" | "approved" | "rejected" | "withdrawal_requested";
defineProps<{
  namespace: string;
  generationId: number;
  active: boolean;
  item: CatalogEvidenceItem;
  history: CatalogEvidenceReviewHistory | null;
  withdrawals: CatalogEvidenceWithdrawalHistory | null;
  reason: string;
  loading: boolean;
}>();
const emit = defineEmits<{
  close: [];
  nextHistory: [];
  firstHistory: [];
  nextWithdrawals: [];
  firstWithdrawals: [];
  "update:reason": [value: string];
  review: [status: ReviewStatus, label: string];
}>();
const { t } = useI18n();
const { scopes } = storeToRefs(storeAuth());
</script>

<template>
  <div class="d-flex flex-column ga-2">
    <h3>
      {{ t("common.details") }} · {{ item.catalog_title ?? item.catalog_id }}
    </h3>
    <p>{{ item.catalog_id }}</p>
    <p>
      {{ t("community.evidence-state") }}:
      {{
        item.state === "active"
          ? t("intelligence.active")
          : item.state === "tombstoned"
            ? t("intelligence.revoked")
            : item.state === "conflicted"
              ? t("community.status-conflicted")
              : t("intelligence.unavailable")
      }}
    </p>
    <p>
      {{ t("scan.section-providers") }}: {{ item.provider }} ·
      {{ item.provider_id ?? t("intelligence.unavailable") }}
    </p>
    <p>
      {{ t("intelligence.origin") }}:
      {{ item.source_namespace ?? t("intelligence.unavailable") }} ·
      {{ item.source_release ?? t("intelligence.unavailable") }}
    </p>
    <p>
      {{ t("community.review-reference-available") }}:
      {{
        t(
          item.review_reference_known
            ? "intelligence.confirmed"
            : "intelligence.unavailable",
        )
      }}
    </p>
    <p>
      {{ t("common.platform") }}: {{ item.platform }} ·
      {{ t("settings.language") }}:
      {{ item.language ?? t("intelligence.unavailable") }} ·
      {{ t("platform.region") }}:
      {{ item.region ?? t("intelligence.unavailable") }}
    </p>
    <p>
      {{ t("common.kind") }}:
      {{
        item.categories
          .map((category) => t(`community.category-${category}`))
          .join(", ") || t("intelligence.unavailable")
      }}
      · {{ t("community.validity") }}:
      {{ t(`community.validity-${item.validity}`) }}
    </p>
    <p>{{ item.valid_from ?? "–" }} — {{ item.valid_until ?? "–" }}</p>
    <p>
      {{ t("community.recorded-source-count") }}:
      {{ item.recorded_independent_sources ?? t("intelligence.unavailable") }}
      · {{ t("platform.generation") }} {{ generationId }}
    </p>
    <p v-if="item.unknown_source_records">
      {{ t("intelligence.unavailable") }}: {{ item.unknown_source_records }}
    </p>
    <p>{{ t("community.editorial-only") }}</p>
    <p v-if="item.retracted_evidence_key">
      {{ t("intelligence.revoked") }}: {{ item.retracted_evidence_key }}
    </p>
    <CommunityWithdrawalPreview
      v-if="active && item.state === 'active'"
      :namespace="namespace"
      :generation-id="generationId"
      :evidence-key="item.evidence_key"
      :evidence-id="item.id"
      :review-revision="item.review_revision"
      :review-status="item.review_status"
    />
    <h4>{{ t("intelligence.history") }}</h4>
    <ZABtn
      v-if="history"
      size="small"
      variant="text"
      @click="emit('firstHistory')"
      >{{ t("common.refresh") }}</ZABtn
    >
    <p v-for="event in history?.items" :key="event.revision">
      {{ event.revision }} · {{ event.status }} ·
      {{ event.actor_id ?? t("intelligence.unavailable") }} ·
      {{ event.created_at }} · {{ event.reason }}
    </p>
    <ZABtn
      v-if="history?.next_after"
      size="small"
      variant="text"
      @click="emit('nextHistory')"
      >{{ t("common.next-page") }}</ZABtn
    >
    <h4>{{ t("community.withdrawal-history") }}</h4>
    <ZABtn
      v-if="withdrawals"
      size="small"
      variant="text"
      @click="emit('firstWithdrawals')"
      >{{ t("common.refresh") }}</ZABtn
    >
    <p>{{ t("community.withdrawal-history-limited") }}</p>
    <p v-for="event in withdrawals?.items" :key="event.id">
      {{ event.generation_id }} ·
      {{ event.release_id ?? t("intelligence.unavailable") }} ·
      {{ event.revision }} · {{ event.recorded_at }} ·
      {{ t("community.withdrawal-validation") }}:
      {{
        t(
          event.semantic_validated
            ? "intelligence.confirmed"
            : "intelligence.unavailable",
        )
      }}
    </p>
    <ZABtn
      v-if="withdrawals?.next_after"
      size="small"
      variant="text"
      @click="emit('nextWithdrawals')"
      >{{ t("common.next-page") }}</ZABtn
    >
    <div
      v-if="active && scopes.includes('users.write')"
      class="d-flex flex-wrap ga-2"
    >
      <ZATextField
        :model-value="reason"
        :label="t('community.review-reason')"
        @update:model-value="emit('update:reason', $event)"
      />
      <ZABtn
        size="small"
        :disabled="!reason.trim()"
        :loading="loading"
        @click="emit('review', 'in_review', t('community.review-start'))"
        >{{ t("community.review-start") }}</ZABtn
      >
      <ZABtn
        v-if="item.state === 'active'"
        size="small"
        :disabled="
          !reason.trim() ||
          item.validity !== 'valid' ||
          !item.source_namespace ||
          !item.source_release ||
          !item.review_reference_known
        "
        :loading="loading"
        @click="emit('review', 'approved', t('community.review-approve'))"
        >{{ t("community.review-approve") }}</ZABtn
      >
      <ZABtn
        size="small"
        :disabled="!reason.trim()"
        :loading="loading"
        @click="emit('review', 'rejected', t('community.review-reject'))"
        >{{ t("community.review-reject") }}</ZABtn
      >
      <ZABtn
        v-if="item.state === 'active'"
        size="small"
        :disabled="!reason.trim()"
        :loading="loading"
        @click="
          emit(
            'review',
            'withdrawal_requested',
            t('community.request-withdrawal'),
          )
        "
        >{{ t("community.request-withdrawal") }}</ZABtn
      >
    </div>
    <ZABtn variant="text" size="small" @click="emit('close')">{{
      t("common.close")
    }}</ZABtn>
  </div>
</template>
