<script setup lang="ts">
import { ZAAlert, ZABtn } from "@v2/lib";
import { storeToRefs } from "pinia";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  EditorialJobResponse,
  EditorialSelectionFilters,
  EditorialSelectionMembershipItem,
  EditorialSelectionResponse,
} from "@/__generated__";
import { configApi } from "@/services/api/config";
import CommunityJob from "@/v2/components/Community/CommunityJob.vue";
import CommunitySelectionPreview from "@/v2/components/Community/CommunitySelectionPreview.vue";
import CommunitySelectionRecovery from "@/v2/components/Community/CommunitySelectionRecovery.vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";
import { normalizedFilterKey } from "@/v2/components/Community/selectionFilterKey";
import { useConfirm } from "@/v2/composables/useConfirm";
import storeAuth from "@/v2/data/adapters/legacy/stores/auth";

const props = defineProps<{
  target: "catalog" | "contribution" | "conflict";
  namespace: string;
  filters: EditorialSelectionFilters;
  pageIds: (string | number)[];
}>();
const emit = defineEmits<{
  membership: [selected: Record<string, boolean>];
  availability: [ready: boolean];
}>();
const { t } = useI18n();
const { scopes } = storeToRefs(storeAuth());
const route = useRoute();
const router = useRouter();
const confirm = useConfirm();
const selection = ref<EditorialSelectionResponse | null>(null);
const membership = ref<Record<string, boolean>>({});
const membershipReady = ref(false);
const busy = ref(false);
const error = ref("");
const root = "/metadata-catalog/curation/selections";
const routeKey = computed(() =>
  props.target === "catalog"
    ? "catalog_selection"
    : props.target === "conflict"
      ? "conflict_selection"
      : "contribution_selection",
);
const selectionId = computed(() =>
  typeof route.query[routeKey.value] === "string"
    ? (route.query[routeKey.value] as string)
    : "",
);
const jobKey = computed(() => `${props.target}_job`);
const jobId = computed(() =>
  typeof route.query[jobKey.value] === "string"
    ? (route.query[jobKey.value] as string)
    : "",
);
const filterKey = computed(() =>
  normalizedFilterKey(props.target, props.namespace, props.filters),
);
let currentFilter = filterKey.value;
let timer: ReturnType<typeof setTimeout> | undefined;
let sequence = 0;
function stop() {
  if (timer) clearTimeout(timer);
  timer = undefined;
}
function setMembership(value: Record<string, boolean>) {
  membership.value = value;
  emit("membership", value);
}
async function loadMembership() {
  membershipReady.value = false;
  emit("availability", false);
  if (
    !selection.value ||
    selection.value.state !== "ready" ||
    !props.pageIds.length
  ) {
    setMembership({});
    return;
  }
  const id = selection.value.id;
  const pageSignature = JSON.stringify(props.pageIds);
  try {
    const rows = (
      await configApi.post<EditorialSelectionMembershipItem[]>(
        `${root}/${id}/membership`,
        { source_ids: props.pageIds },
      )
    ).data;
    if (
      selection.value?.id === id &&
      JSON.stringify(props.pageIds) === pageSignature
    ) {
      setMembership(
        Object.fromEntries(
          rows.map((row) => [String(row.source_id), row.selected]),
        ),
      );
      membershipReady.value = true;
      emit("availability", true);
    }
  } catch (cause) {
    error.value = communityErrorKey(cause);
  }
}
async function poll(id: string) {
  const request = ++sequence;
  try {
    const result = (
      await configApi.get<EditorialSelectionResponse>(`${root}/${id}`)
    ).data;
    if (request !== sequence || selectionId.value !== id) return;
    if (
      normalizedFilterKey(result.target, result.namespace, result.filters) !==
      filterKey.value
    ) {
      await reset(false);
      error.value = "community.stale";
      return;
    }
    selection.value = result;
    if (
      result.state === "building" ||
      result.state === "validating" ||
      result.state === "previewing"
    )
      timer = setTimeout(() => void poll(id), 1500);
    else await loadMembership();
  } catch (cause) {
    if (request === sequence) error.value = communityErrorKey(cause);
  }
}
async function reset(remove = true) {
  const id = selection.value?.id || selectionId.value;
  stop();
  sequence++;
  selection.value = null;
  membershipReady.value = false;
  emit("availability", false);
  setMembership({});
  if (id && remove) {
    try {
      await configApi.delete(`${root}/${id}`);
    } catch (cause) {
      error.value = communityErrorKey(cause);
    }
  }
  await router.replace({
    query: { ...route.query, [routeKey.value]: undefined },
  });
}
async function create(mode: "filtered" | "explicit") {
  const requestedFilter = filterKey.value;
  if (
    mode === "filtered" &&
    !(await confirm({
      title: t("community.select-filtered"),
      body: t("community.review-confirm"),
      tone: "warning",
    }))
  )
    return null;
  if (filterKey.value !== requestedFilter) return null;
  busy.value = true;
  error.value = "";
  try {
    const result = (
      await configApi.post<EditorialSelectionResponse>(root, {
        namespace: props.namespace,
        target: props.target,
        mode,
        filters: props.filters,
      })
    ).data;
    if (filterKey.value !== requestedFilter) return null;
    selection.value = result;
    await router.replace({
      query: { ...route.query, [routeKey.value]: result.id },
    });
    return result;
  } catch (cause) {
    error.value = communityErrorKey(cause);
    return null;
  } finally {
    busy.value = false;
  }
}
async function change(
  ids: (string | number)[],
  excluded: boolean,
  base = selection.value,
) {
  if (!base || base.state !== "ready" || !ids.length) return;
  stop();
  sequence++;
  busy.value = true;
  error.value = "";
  try {
    const result = (
      await configApi.post<EditorialSelectionResponse>(
        `${root}/${base.id}/members`,
        { source_ids: ids, excluded, expected_revision: base.revision },
      )
    ).data;
    if (selection.value?.id === base.id) {
      selection.value = result;
      await loadMembership();
    }
  } catch (cause) {
    error.value = communityErrorKey(cause);
  } finally {
    busy.value = false;
  }
}
async function selectPage() {
  const base = selection.value ?? (await create("explicit"));
  if (base) await change(props.pageIds, false, base);
}
async function toggle(id: string | number) {
  if (!membershipReady.value || !(String(id) in membership.value) || busy.value)
    return;
  await change([id], !!membership.value[String(id)]);
}
async function preview(
  action: "reserve_review" | "translation_assignment" | "package_preview",
) {
  if (!selection.value) return;
  stop();
  sequence++;
  busy.value = true;
  error.value = "";
  try {
    selection.value = (
      await configApi.post<EditorialSelectionResponse>(
        `${root}/${selection.value.id}/preview`,
        { action, expected_revision: selection.value.revision },
      )
    ).data;
    if (selection.value.state === "previewing") void poll(selection.value.id);
  } catch (cause) {
    error.value = communityErrorKey(cause);
  } finally {
    busy.value = false;
  }
}
async function retry() {
  if (!selection.value) return;
  stop();
  sequence++;
  busy.value = true;
  error.value = "";
  try {
    selection.value = (
      await configApi.post<EditorialSelectionResponse>(
        `${root}/${selection.value.id}/retry`,
      )
    ).data;
    if (
      ["building", "validating", "previewing"].includes(selection.value.state)
    )
      void poll(selection.value.id);
  } catch (cause) {
    error.value = communityErrorKey(cause);
  } finally {
    busy.value = false;
  }
}
async function confirmJob() {
  const current = selection.value;
  if (
    !current ||
    !current.preview_counts ||
    current.preview_revision !== current.revision
  )
    return;
  const id = current.id;
  const revision = current.revision;
  const attempt = current.preview_attempt;
  const checkedFilter = filterKey.value;
  if (
    !(await confirm({
      title: t("community.job-confirm"),
      body: t("community.preview-safe"),
      tone: "warning",
    }))
  )
    return;
  if (
    !selection.value ||
    selection.value.id !== id ||
    selection.value.revision !== revision ||
    selection.value.preview_attempt !== attempt ||
    filterKey.value !== checkedFilter
  )
    return;
  stop();
  sequence++;
  busy.value = true;
  error.value = "";
  emit("availability", false);
  setMembership({});
  try {
    const job = (
      await configApi.post<EditorialJobResponse>(`${root}/${id}/confirm`, {
        expected_revision: revision,
        preview_attempt: attempt,
      })
    ).data;
    await router.replace({ query: { ...route.query, [jobKey.value]: job.id } });
  } catch (cause) {
    error.value = communityErrorKey(cause);
    await poll(id);
  } finally {
    busy.value = false;
  }
}
async function closeJob() {
  stop();
  sequence++;
  selection.value = null;
  emit("availability", false);
  setMembership({});
  await router.replace({
    query: {
      ...route.query,
      [jobKey.value]: undefined,
      [routeKey.value]: undefined,
    },
  });
}
watch(filterKey, async (value) => {
  if (value !== currentFilter) {
    currentFilter = value;
    if (selectionId.value && !jobId.value) {
      await reset();
      error.value = "community.stale";
    }
  }
});
watch(
  [selectionId, jobId],
  ([id, activeJob]) => {
    stop();
    sequence++;
    if (activeJob) {
      membershipReady.value = false;
      emit("availability", false);
      setMembership({});
    } else if (!id) {
      selection.value = null;
      membershipReady.value = false;
      emit("availability", false);
      setMembership({});
    } else void poll(id);
  },
  { immediate: true },
);
watch(
  () => props.pageIds,
  () => void loadMembership(),
);
onBeforeUnmount(() => {
  stop();
  sequence++;
  emit("availability", false);
  setMembership({});
});
defineExpose({ toggle });
</script>

<template>
  <section
    v-if="scopes.includes('users.write')"
    class="d-flex flex-column ga-2"
  >
    <CommunityJob v-if="jobId" :id="jobId" @close="closeJob" />
    <template v-else>
      <h3>{{ t("intelligence.selection") }}</h3>
      <ZAAlert v-if="error" type="error">{{ t(error) }}</ZAAlert>
      <CommunitySelectionRecovery
        v-if="error === 'community.selection-quota'"
      />
      <div class="d-flex flex-wrap ga-2">
        <ZABtn v-if="!selection" :loading="busy" @click="create('filtered')">{{
          t("community.select-filtered")
        }}</ZABtn>
        <ZABtn v-if="!selection" :loading="busy" @click="create('explicit')">{{
          t("intelligence.select-individual")
        }}</ZABtn>
        <ZABtn
          :disabled="
            !pageIds.length || (!!selection && selection.state !== 'ready')
          "
          :loading="busy"
          @click="selectPage"
          >{{ t("community.select-page") }}</ZABtn
        >
        <ZABtn
          v-if="selection"
          variant="text"
          :loading="busy"
          @click="reset()"
          >{{ t("community.selection-reset") }}</ZABtn
        >
      </div>
      <template v-if="selection">
        <p>
          {{
            t("intelligence.selected-count", {
              count: selection.selected_count,
            })
          }}
        </p>
        <p
          v-if="
            selection.state === 'building' || selection.state === 'validating'
          "
        >
          {{ t("intelligence.selection-building") }} ·
          {{ selection.processed_count }}
        </p>
        <p v-else-if="selection.state === 'previewing'">
          {{ t("community.selection-previewing") }} ·
          {{ selection.processed_count }}
        </p>
        <ZAAlert
          v-else-if="['stale', 'expired'].includes(selection.state)"
          type="warning"
          >{{ t("community.stale") }}</ZAAlert
        >
        <ZAAlert v-else-if="selection.state === 'failed'" type="error">{{
          t(
            selection.error_code === "selection_limit_exceeded"
              ? "community.selection-limit"
              : "intelligence.load-error",
          )
        }}</ZAAlert>
        <ZABtn
          v-if="
            ['failed', 'building', 'validating', 'previewing'].includes(
              selection.state,
            ) && selection.error_code !== 'selection_limit_exceeded'
          "
          variant="text"
          :loading="busy"
          @click="retry"
          >{{ t("common.refresh") }}</ZABtn
        >
        <div
          v-if="selection.state === 'ready' && selection.selected_count"
          class="d-flex flex-wrap ga-2"
        >
          <ZABtn :loading="busy" @click="preview('reserve_review')"
            >{{ t("intelligence.preview") }} ·
            {{ t("community.review-start") }}</ZABtn
          >
          <ZABtn
            v-if="target === 'contribution'"
            :loading="busy"
            @click="preview('package_preview')"
          >
            {{ t("community.package-candidate-preview") }}
          </ZABtn>
          <ZABtn
            v-if="
              target === 'catalog' && filters.locale && filters.missing === true
            "
            :loading="busy"
            @click="preview('translation_assignment')"
            >{{ t("intelligence.preview") }} ·
            {{ t("community.assign-translation") }}</ZABtn
          >
        </div>
        <CommunitySelectionPreview
          :selection="selection"
          :busy="busy"
          @confirm="confirmJob"
        />
      </template>
    </template>
  </section>
</template>
