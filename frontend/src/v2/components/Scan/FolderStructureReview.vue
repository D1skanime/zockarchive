<script setup lang="ts">
import { ZABtn, ZADialog } from "@v2/lib";
import { ref } from "vue";
import { useI18n } from "vue-i18n";
import type { FolderReviewCase } from "@/__generated__/models/FolderReviewCase";
import type { FolderReviewInventory } from "@/__generated__/models/FolderReviewInventory";

type Choice = "collection" | "single_game" | "later" | "revoke";
defineProps<{
  inventory: FolderReviewInventory | null;
  cases: FolderReviewCase[];
  platform: string;
  canManage: boolean;
  loading: boolean;
  error: "failed" | "stale" | null;
  pending: boolean;
}>();
const emit = defineEmits<{
  load: [];
  advance: [];
  nextPage: [];
  choose: [
    item: FolderReviewCase,
    choice: "collection" | "single_game" | "later",
  ];
  revoke: [item: FolderReviewCase];
  resume: [];
  cancel: [];
}>();
const { t, te } = useI18n();
const selected = ref<{ item: FolderReviewCase; choice: Choice } | null>(null);
function reason(value: string) {
  const key = `scan.folder-review-reason-${value.replaceAll("_", "-")}`;
  return te(key) ? t(key) : t("scan.folder-review-reason-other");
}
function confirm() {
  if (!selected.value) return;
  const { item, choice } = selected.value;
  selected.value = null;
  if (choice === "revoke") emit("revoke", item);
  else emit("choose", item, choice);
}
</script>

<template>
  <section class="folder-review" aria-labelledby="folder-review-title">
    <h3 id="folder-review-title">{{ t("scan.folder-review-title") }}</h3>
    <p>{{ t("scan.folder-review-explanation") }}</p>
    <p v-if="error" role="alert">
      {{
        t(
          error === "stale"
            ? "scan.folder-review-stale"
            : "scan.folder-review-error",
        )
      }}
    </p>
    <p v-if="loading" role="status">{{ t("scan.folder-review-loading") }}</p>
    <template v-if="pending">
      <p role="status">{{ t("scan.folder-review-pending") }}</p>
      <ZABtn :disabled="loading" @click="emit('resume')">{{
        t("scan.folder-review-continue")
      }}</ZABtn>
      <ZABtn @click="emit('cancel')">{{
        t("scan.folder-review-cancel")
      }}</ZABtn>
    </template>
    <template v-else>
      <ZABtn
        v-if="!inventory"
        :disabled="loading || !canManage"
        @click="emit('load')"
        >{{ t("scan.folder-review-load") }}</ZABtn
      >
      <template v-else>
        <p v-if="!inventory.complete">
          {{ t("scan.folder-review-partial", { n: inventory.entry_count }) }}
        </p>
        <p
          v-if="inventory.status === 'pending' && inventory.work_phase"
          role="status"
        >
          {{
            t(
              inventory.work_phase === "listing"
                ? "scan.folder-review-listing-progress"
                : "scan.folder-review-analysis-progress",
              { n: inventory.generation },
            )
          }}
        </p>
        <p v-if="inventory.status === 'revalidating'" role="status">
          {{
            t("scan.folder-review-validation", {
              done: inventory.validated_directories,
              total: inventory.validation_directories,
            })
          }}
        </p>
        <p
          v-if="inventory.pending_reason === 'deferred_subtrees_excluded'"
          role="status"
        >
          {{ t("scan.folder-review-deferred") }}
        </p>
        <p v-if="inventory.complete && !cases.length">
          {{ t("scan.folder-review-empty") }}
        </p>
        <article
          v-for="item in cases"
          :key="item.work_id"
          class="folder-review__case"
        >
          <h4>{{ item.relative_path || t("scan.folder-review-root") }}</h4>
          <p>{{ t("scan.folder-review-platform", { platform }) }}</p>
          <p>{{ reason(item.reason) }}</p>
          <p>
            {{
              t("scan.folder-review-scope", {
                n: item.entries,
                affected: item.affected_cases.length,
              })
            }}
          </p>
          <ul v-if="item.affected_cases.length">
            <li v-for="id in item.affected_cases" :key="id">
              {{
                cases.find((c) => c.work_id === id)?.relative_path ||
                t("scan.folder-review-case-id", { id })
              }}
            </li>
          </ul>
          <p v-if="item.affected_cases_truncated">
            {{ t("scan.folder-review-truncated") }}
          </p>
          <p>{{ t("scan.folder-review-conflicts") }}</p>
          <p v-if="item.decision">
            {{
              t("scan.folder-review-existing", {
                decision: t(
                  `scan.folder-review-choice-${item.decision.replaceAll("_", "-")}`,
                ),
              })
            }}
          </p>
          <div v-if="canManage" class="folder-review__actions">
            <ZABtn
              v-for="choice in ['collection', 'single_game', 'later'] as const"
              :key="choice"
              :disabled="loading || (choice === 'later' && !item.defer_allowed)"
              @click="selected = { item, choice }"
              >{{
                t(`scan.folder-review-choice-${choice.replaceAll("_", "-")}`)
              }}</ZABtn
            >
            <ZABtn
              v-if="item.decision_id"
              :disabled="loading"
              @click="selected = { item, choice: 'revoke' }"
              >{{ t("scan.folder-review-choice-revoke") }}</ZABtn
            >
          </div>
        </article>
        <ZABtn
          v-if="!inventory.complete"
          :disabled="loading || !canManage"
          @click="emit('advance')"
          >{{ t("scan.folder-review-continue") }}</ZABtn
        >
        <ZABtn
          v-if="inventory.next_case != null"
          :disabled="loading || !canManage"
          @click="emit('nextPage')"
          >{{ t("scan.folder-review-more") }}</ZABtn
        >
        <ZABtn :disabled="loading || !canManage" @click="emit('load')">{{
          t("scan.folder-review-refresh")
        }}</ZABtn>
      </template>
    </template>
    <ZADialog
      :model-value="!!selected"
      width="480"
      @update:model-value="!$event && (selected = null)"
    >
      <template #header>{{ t("scan.folder-review-confirm-title") }}</template>
      <template #content
        ><p>{{ t("scan.folder-review-confirm-body") }}</p>
        <p v-if="selected?.choice === 'later'">
          {{ t("scan.folder-review-deferred") }}
        </p>
        <p v-if="selected">
          {{ selected.item.relative_path }}:
          {{
            t(
              `scan.folder-review-choice-${selected.choice.replaceAll("_", "-")}`,
            )
          }}
        </p></template
      >
      <template #footer
        ><ZABtn @click="selected = null">{{
          t("scan.folder-review-cancel")
        }}</ZABtn
        ><ZABtn @click="confirm">{{
          t("scan.folder-review-confirm")
        }}</ZABtn></template
      >
    </ZADialog>
  </section>
</template>

<style scoped>
.folder-review {
  display: grid;
  gap: 12px;
  min-width: 0;
  grid-template-columns: minmax(0, 1fr);
  overflow-wrap: anywhere;
}
.folder-review__case {
  border: 1px solid var(--r-color-border);
  border-radius: 8px;
  padding: 16px;
  min-width: 0;
  overflow-wrap: anywhere;
}
.folder-review__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
</style>
