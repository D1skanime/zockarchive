<script setup lang="ts">
import { ZAAlert, ZABtn, ZACard, ZACollapsible, ZATag } from "@v2/lib";
import type { Emitter } from "mitt";
import { inject, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import type { ReviewCaseDetail, ReviewDaysPage } from "@/__generated__";
import api from "@/services/api";
import type { Events } from "@/types/emitter";
import LearningFeedback from "@/v2/components/Intelligence/LearningFeedback.vue";
import {
  filenameRegion,
  filenameSuffix,
  reviewTitle,
} from "@/v2/components/Intelligence/reviewPresentation";
import { learningReasonKey } from "@/v2/components/MatchRom/types";
import { useCan } from "@/v2/composables/useCan";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";

const props = defineProps<{ detail: ReviewCaseDetail | null }>();
const emit = defineEmits<{ refresh: []; history: [offset: number] }>();
const { t } = useI18n();
const canMatch = useCan("rom.match");
const canEdit = useCan("rom.edit");
const confirm = useConfirm();
const snackbar = useSnackbar();
const emitter = inject<Emitter<Events>>("emitter");
const days = ref<ReviewDaysPage | null>(null);
let daysSequence = 0;
function reasonLabel(reason: string) {
  if (reason === "no_compatible_candidate")
    return t("intelligence.local-no-candidate");
  const key = learningReasonKey(reason);
  return key ? t(key) : reason;
}
watch(
  () => props.detail?.case.id,
  () => {
    days.value = null;
    daysSequence++;
  },
);

async function loadDays(offset = 0) {
  if (!props.detail) return;
  const sequence = ++daysSequence;
  try {
    const { data } = await api.get<ReviewDaysPage>(
      `/intelligence/review/cases/${props.detail.case.id}/days`,
      { params: { limit: 10, offset } },
    );
    if (sequence === daysSequence) days.value = data;
  } catch {
    snackbar.error(t("intelligence.load-error"));
  }
}

async function match(searchText?: string) {
  if (!props.detail) return;
  try {
    const { data } = await romApi.getRomSimple({
      romId: props.detail.case.rom_id,
    });
    emitter?.emit(
      "showMatchRomDialog",
      searchText ? { rom: data, searchText } : data,
    );
  } catch {
    snackbar.error(t("intelligence.load-error"));
  }
}

async function retract(id: number) {
  if (
    !(await confirm({
      title: t("intelligence.retract"),
      body: t("intelligence.retract-confirm"),
      tone: "danger",
    }))
  )
    return;
  try {
    await api.delete(`/metadata-learning/links/${id}`);
    emit("refresh");
  } catch {
    snackbar.error(t("intelligence.selection-error"));
  }
}
</script>

<template>
  <ZACard class="review-detail pa-4">
    <h2>{{ t("intelligence.details") }}</h2>
    <p v-if="!detail" class="pt-3">{{ t("intelligence.no-case") }}</p>
    <div v-else class="d-flex flex-column ga-3 pt-3">
      <div>
        <h3>{{ reviewTitle(detail.case.name, detail.case.file_name) }}</h3>
        <p
          v-if="
            detail.case.name === detail.case.file_name &&
            reviewTitle(detail.case.name, detail.case.file_name) !==
              detail.case.file_name
          "
        >
          {{ t("intelligence.title-from-filename") }}
        </p>
        <p>
          {{ detail.case.platform_name
          }}<span v-if="filenameRegion(detail.case.file_name)">
            · {{ t("intelligence.filename-region") }}:
            {{ filenameRegion(detail.case.file_name) }}</span
          >
        </p>
        <p
          v-if="
            detail.case.file_name !==
            reviewTitle(detail.case.name, detail.case.file_name)
          "
        >
          {{ t("intelligence.filename") }}: {{ detail.case.file_name }}
        </p>
        <p v-else>{{ t("intelligence.name-from-filename") }}</p>
        <ZATag>{{ t(`intelligence.${detail.case.problem_group}`) }}</ZATag>
        <ZATag>{{ t(`intelligence.${detail.case.status}`) }}</ZATag>
        <ZATag v-if="detail.case.reserved">{{
          t("intelligence.reserved")
        }}</ZATag>
      </div>
      <p>{{ t("intelligence.historical-decision") }}</p>
      <LearningFeedback
        v-if="detail.case.status === 'confirmed'"
        :detail="detail"
      />
      <p>
        {{
          detail.case.problem_group === "no_compatible_candidate"
            ? t("intelligence.local-no-candidate")
            : t(`intelligence.${detail.case.problem_group}`)
        }}
      </p>
      <div>
        <h3>{{ t("intelligence.detected-info") }}</h3>
        <p>{{ t("intelligence.game") }}: {{ detail.case.name }}</p>
        <p>{{ t("intelligence.platform") }}: {{ detail.case.platform_name }}</p>
        <p>
          {{ t("intelligence.filename-region") }}:
          {{
            filenameRegion(detail.case.file_name) ??
            t("intelligence.unavailable")
          }}
        </p>
        <p v-if="filenameSuffix(detail.case.file_name)">
          {{ t("intelligence.filename-suffix") }}:
          {{ filenameSuffix(detail.case.file_name) }}
        </p>
      </div>
      <ZABtn v-if="canMatch" @click="match()">{{
        t("intelligence.match")
      }}</ZABtn>
      <div>
        <h3>{{ t("intelligence.provider-observations") }}</h3>
        <p v-if="!detail.provider_observations.length">
          {{ t("intelligence.provider-not-recorded") }}
        </p>
        <p
          v-for="observation in detail.provider_observations"
          :key="`${observation.provider}:${observation.outcome}`"
        >
          {{ observation.provider }}:
          {{
            !observation.selected
              ? t("intelligence.provider-not-selected")
              : !observation.invoked
                ? t("intelligence.provider-not-invoked")
                : observation.outcome === "no_match"
                  ? t("intelligence.provider-no-match")
                  : observation.outcome === "matched"
                    ? t("intelligence.provider-matched")
                    : observation.outcome === "failed"
                      ? t("intelligence.provider-failed")
                      : t("intelligence.unavailable")
          }}
        </p>
        <p>{{ t("intelligence.provider-query-not-recorded") }}</p>
      </div>
      <ZACollapsible :title="t('intelligence.technical-details')">
        <div class="pa-3 d-flex flex-column ga-3">
          <p>
            {{ t("intelligence.priority") }}:
            {{ t(`intelligence.${detail.case.priority_reason}`) }}
          </p>
          <ZAAlert type="info">{{ t("intelligence.not-calibrated") }}</ZAAlert>
          <p>
            {{ t("intelligence.decision") }}:
            {{
              detail.decision.level === "open"
                ? t("intelligence.open")
                : (detail.decision.level ?? t("intelligence.unavailable"))
            }}
          </p>
          <p>
            {{ t("intelligence.origin") }}:
            {{
              detail.decision.origin === "ordinary"
                ? t("intelligence.origin-ordinary")
                : (detail.decision.origin ?? t("intelligence.unavailable"))
            }}
          </p>
          <p>
            {{ t("intelligence.model") }}:
            {{ detail.decision.model_version ?? t("intelligence.unavailable") }}
          </p>
          <p>
            {{ t("intelligence.catalog") }}:
            <span v-if="detail.decision.catalog_versions?.length">
              {{
                detail.decision.catalog_versions
                  .map(
                    (v) =>
                      `${v.generation_id ?? "–"} / ${v.projection_version} / ${v.validity_boundary ?? "–"}`,
                  )
                  .join(", ")
              }}
            </span>
            <span v-else>{{ t("intelligence.unavailable") }}</span>
          </p>
          <div v-if="detail.decision.reasons?.length">
            <strong>{{ t("intelligence.reasons") }}</strong>
            <ul>
              <li v-for="reason in detail.decision.reasons" :key="reason">
                {{ reasonLabel(reason) }}
              </li>
            </ul>
          </div>
          <div>
            <h3>{{ t("intelligence.candidates") }}</h3>
            <p v-if="!detail.decision.candidates?.length">
              {{ t("intelligence.unavailable") }}
            </p>
            <div
              v-for="candidate in detail.decision.candidates"
              :key="`${candidate.provider}:${candidate.provider_id}`"
              class="py-2"
            >
              <strong>{{ candidate.title }}</strong>
              <p>{{ candidate.provider }}: {{ candidate.provider_id }}</p>
              <p>
                {{ t("intelligence.evidence") }}:
                {{
                  candidate.independent_evidence_count ??
                  t("intelligence.unavailable")
                }}
              </p>
              <p v-if="candidate.evidence_incomplete">
                {{ t("intelligence.incomplete") }}
              </p>
              <p v-if="candidate.reasons?.length">
                {{ candidate.reasons.map(reasonLabel).join(", ") }}
              </p>
              <p v-for="evidence in candidate.evidence" :key="evidence.id">
                {{
                  t("intelligence.evidence-source", {
                    id: evidence.id,
                    rom: evidence.rom_id ?? "–",
                    platform: evidence.platform_id,
                    state: t(
                      evidence.active
                        ? "intelligence.active"
                        : "intelligence.inactive",
                    ),
                  })
                }}
              </p>
              <ZABtn
                v-if="canMatch"
                size="small"
                variant="text"
                @click="match(candidate.title)"
                >{{ t("intelligence.review-candidate") }}</ZABtn
              >
            </div>
          </div>
          <div
            v-for="link in detail.links"
            :key="link.id"
            class="d-flex flex-wrap align-center ga-2"
          >
            <span>{{ link.provider }}: {{ link.provider_id }}</span>
            <ZABtn
              v-if="canEdit"
              size="small"
              variant="text"
              @click="retract(link.id)"
              >{{ t("intelligence.retract") }}</ZABtn
            >
          </div>
          <p v-if="detail.links_truncated">
            {{ t("intelligence.links-truncated") }}
          </p>
        </div>
      </ZACollapsible>
      <ZACollapsible :title="t('intelligence.history')">
        <div class="pa-3">
          <h3>{{ t("intelligence.history") }}</h3>
          <div v-for="entry in detail.history" :key="entry.id" class="py-2">
            {{ new Date(entry.observed_at).toLocaleString() }} ·
            {{
              entry.level === "open"
                ? t("intelligence.open")
                : (entry.level ?? t("intelligence.unavailable"))
            }}
            ·
            {{ entry.model_version ?? t("intelligence.unavailable") }}
            ·
            {{
              entry.origin === "ordinary"
                ? t("intelligence.origin-ordinary")
                : (entry.origin ?? t("intelligence.unavailable"))
            }}
            <p v-if="entry.reasons?.length">
              {{ entry.reasons.map(reasonLabel).join(", ") }}
            </p>
            <p v-if="entry.compacted">{{ t("intelligence.compacted") }}</p>
          </div>
          <ZABtn class="mt-3" size="small" @click="loadDays()">{{
            t("intelligence.daily-history")
          }}</ZABtn>
          <div v-if="days">
            <p
              v-for="day in days.items"
              :key="`${day.day}:${day.model_version}`"
            >
              {{ day.day }} ·
              {{ day.model_version ?? t("intelligence.unavailable") }} ·
              {{ day.count }}
            </p>
            <div class="d-flex flex-wrap ga-2">
              <ZABtn
                size="small"
                :disabled="days.offset === 0"
                @click="loadDays(Math.max(0, days.offset - days.limit))"
                >{{ t("common.previous-page") }}</ZABtn
              >
              <ZABtn
                size="small"
                :disabled="days.offset + days.items.length >= days.total"
                @click="loadDays(days.offset + days.limit)"
                >{{ t("common.next-page") }}</ZABtn
              >
            </div>
          </div>
          <div class="d-flex flex-wrap ga-2">
            <ZABtn
              size="small"
              :disabled="detail.history_offset === 0"
              @click="
                emit(
                  'history',
                  Math.max(0, detail.history_offset - detail.history_limit),
                )
              "
              >{{ t("common.previous-page") }}</ZABtn
            >
            <ZABtn
              size="small"
              :disabled="
                detail.history_offset + detail.history.length >=
                detail.history_total
              "
              @click="
                emit('history', detail.history_offset + detail.history_limit)
              "
              >{{ t("common.next-page") }}</ZABtn
            >
          </div>
        </div>
      </ZACollapsible>
    </div>
  </ZACard>
</template>

<style scoped>
.review-detail {
  color: var(--r-color-fg);
  background:
    linear-gradient(var(--r-color-glass-tint), var(--r-color-glass-tint)),
    var(--r-color-bg-elevated);
  overflow-wrap: anywhere;
}
</style>
