import {
  computed,
  onBeforeUnmount,
  onMounted,
  reactive,
  ref,
  watch,
} from "vue";
import { useI18n } from "vue-i18n";
import { useRoute, useRouter } from "vue-router";
import type {
  ReviewCaseDetail,
  ReviewCasesPage,
  ReviewSelectionFilters,
  ReviewSelectionMembership,
  ReviewSelectionResponse,
} from "@/__generated__";
import api from "@/services/api";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useSnackbar } from "@/v2/composables/useSnackbar";

const root = "/intelligence/review";

export function useIntelligenceReview() {
  const { t } = useI18n();
  const route = useRoute();
  const router = useRouter();
  const snackbar = useSnackbar();
  const confirmDialog = useConfirm();
  const filters = reactive<ReviewSelectionFilters>({
    search: "",
    platform_id: null,
    start: null,
    end: null,
    status: null,
    model_version: null,
    group: null,
    last_scan: false,
  });
  const sort = ref<"priority" | "date">("priority");
  const pageSize = ref<50 | 100>(50);
  const offset = ref(0);
  const page = ref<ReviewCasesPage | null>(null);
  const openTotal = ref<number | null>(null);
  const detail = ref<ReviewCaseDetail | null>(null);
  const feedback = ref<ReviewCaseDetail | null>(null);
  const selectedCaseId = ref<number | null>(null);
  const selection = ref<ReviewSelectionResponse | null>(null);
  const membership = ref<Record<number, boolean>>({});
  const mode = ref<"filtered" | "explicit" | null>(null);
  const preview = ref<ReviewSelectionResponse | null>(null);
  const listOnly = ref(false);
  const loading = ref(false);
  const busy = ref(false);
  const error = ref(false);
  let requestSequence = 0;
  let detailSequence = 0;
  let selectionSequence = 0;
  let debounceTimer: ReturnType<typeof setTimeout> | undefined;
  let pollTimer: ReturnType<typeof setTimeout> | undefined;
  let disposed = false;

  const selectionReady = computed(() => selection.value?.state === "ready");
  function normalizedFilters(): ReviewSelectionFilters {
    return {
      ...filters,
      start: filters.start || null,
      end: filters.end || null,
      model_version: filters.model_version || null,
    };
  }
  function params() {
    return {
      ...normalizedFilters(),
      sort: sort.value,
      limit: pageSize.value,
      offset: offset.value,
    };
  }
  async function loadMembership() {
    if (!selection.value || !page.value || !selectionReady.value) {
      membership.value = {};
      return;
    }
    const { data } = await api.post<ReviewSelectionMembership[]>(
      `${root}/selections/${selection.value.id}/membership`,
      { case_ids: page.value.items.map((item) => item.id) },
    );
    membership.value = Object.fromEntries(
      data.map((item) => [item.case_id, item.selected]),
    );
  }
  async function loadPage() {
    const sequence = ++requestSequence;
    loading.value = true;
    error.value = false;
    try {
      const { data } = await api.get<ReviewCasesPage>(`${root}/cases`, {
        params: params(),
      });
      if (sequence !== requestSequence) return;
      page.value = data;
      const selected = selectedCaseId.value;
      if (
        selected !== null &&
        !data.items.some((item) => item.id === selected)
      ) {
        detailSequence++;
        detail.value = null;
        selectedCaseId.value = null;
        const next = data.items.find((item) => item.status === "open");
        if (next) void openCase(next.id, 0, false);
      } else if (selected !== null && !detail.value) {
        void openCase(selected, 0, false);
      }
      if (filters.status === "open") openTotal.value = data.total;
      else {
        const openPage = await api.get<ReviewCasesPage>(`${root}/cases`, {
          params: { ...params(), status: "open", offset: 0, limit: 50 },
        });
        if (sequence !== requestSequence) return;
        openTotal.value = openPage.data.total;
      }
      await loadMembership();
    } catch {
      if (sequence === requestSequence) error.value = true;
    } finally {
      if (sequence === requestSequence) loading.value = false;
    }
  }
  async function openCase(id: number, historyOffset = 0, showDetail = true) {
    if (selectedCaseId.value !== id) detail.value = null;
    selectedCaseId.value = id;
    const sequence = ++detailSequence;
    try {
      const { data } = await api.get<ReviewCaseDetail>(`${root}/cases/${id}`, {
        params: { offset: historyOffset, limit: 10 },
      });
      if (sequence !== detailSequence || disposed) return;
      detail.value = data;
      if (showDetail) listOnly.value = false;
    } catch {
      if (sequence === detailSequence && !disposed)
        snackbar.error(t("intelligence.load-error"));
    }
  }
  async function matched(romId: number) {
    const current = detail.value;
    const detailRequest = detailSequence;
    if (current?.case.rom_id === romId) {
      try {
        const { data } = await api.get<ReviewCaseDetail>(
          `${root}/cases/${current.case.id}`,
          {
            params: { offset: 0, limit: 10 },
          },
        );
        if (!disposed) {
          feedback.value = data;
          if (
            detailSequence === detailRequest &&
            selectedCaseId.value === data.case.id
          )
            detail.value = data;
        }
      } catch {
        snackbar.error(t("intelligence.load-error"));
      }
    }
    await loadPage();
  }
  async function refreshDetail() {
    feedback.value = null;
    if (detail.value)
      await openCase(detail.value.case.id, detail.value.history_offset);
    await loadPage();
  }
  async function pollSelection() {
    if (!selection.value || disposed) return;
    const id = selection.value.id;
    try {
      const { data } = await api.get<ReviewSelectionResponse>(
        `${root}/selections/${id}`,
      );
      if (disposed || selection.value?.id !== id) return;
      selection.value = data;
      if (["building", "queued", "undo_queued"].includes(data.state)) {
        pollTimer = setTimeout(() => void pollSelection(), 3000);
      } else {
        await loadPage();
      }
    } catch {
      snackbar.error(t("intelligence.selection-error"));
    }
  }
  async function createSelection(nextMode: "filtered" | "explicit") {
    const sequence = ++selectionSequence;
    clearTimeout(pollTimer);
    busy.value = true;
    preview.value = null;
    try {
      const { data } = await api.post<ReviewSelectionResponse>(
        `${root}/selections`,
        { filters: normalizedFilters(), mode: nextMode },
      );
      if (sequence !== selectionSequence) return;
      selection.value = data;
      mode.value = nextMode;
      if (data.state === "building") void pollSelection();
      else await loadMembership();
    } catch {
      snackbar.error(t("intelligence.selection-changed"));
    } finally {
      busy.value = false;
    }
  }
  async function toggleCase(id: number, selected: boolean) {
    if (!selection.value || !selectionReady.value) return;
    const sequence = selectionSequence;
    busy.value = true;
    preview.value = null;
    try {
      const suffix =
        selected && mode.value === "explicit" ? "inclusions" : "exclusions";
      const payload =
        suffix === "inclusions"
          ? { case_ids: [id] }
          : { case_ids: [id], excluded: !selected };
      const { data } = await api.post<ReviewSelectionResponse>(
        `${root}/selections/${selection.value.id}/${suffix}`,
        payload,
      );
      if (sequence !== selectionSequence) return;
      selection.value = data;
      await loadMembership();
    } catch {
      snackbar.error(t("intelligence.selection-changed"));
    } finally {
      busy.value = false;
    }
  }
  async function selectionAction(action: "preview" | "confirm" | "undo") {
    if (!selection.value) return;
    const sequence = selectionSequence;
    if (
      action !== "preview" &&
      !(await confirmDialog({
        title: t(`intelligence.${action}`),
        body: t(
          action === "undo"
            ? "intelligence.undo-body"
            : "intelligence.confirm-body",
        ),
        tone: "warning",
      }))
    )
      return;
    if (sequence !== selectionSequence || !selection.value) return;
    busy.value = true;
    try {
      const { data } = await api.post<ReviewSelectionResponse>(
        `${root}/selections/${selection.value.id}/${action}`,
      );
      if (sequence !== selectionSequence) return;
      selection.value = data;
      preview.value = action === "preview" ? data : null;
      if (action !== "preview") void pollSelection();
    } catch {
      preview.value = null;
      snackbar.error(t("intelligence.selection-changed"));
    } finally {
      busy.value = false;
    }
  }
  function changePage(next: number) {
    offset.value = Math.max(0, next);
    void loadPage();
  }
  watch(
    [filters, sort, pageSize],
    () => {
      requestSequence++;
      detailSequence++;
      selectionSequence++;
      clearTimeout(debounceTimer);
      clearTimeout(pollTimer);
      selection.value = null;
      preview.value = null;
      mode.value = null;
      membership.value = {};
      offset.value = 0;
      debounceTimer = setTimeout(() => {
        const query = Object.fromEntries(
          Object.entries(params())
            .filter(
              ([, value]) => value !== null && value !== "" && value !== false,
            )
            .map(([key, value]) => [key, String(value)]),
        );
        void router.replace({ query });
        void loadPage();
      }, 300);
    },
    { deep: true },
  );
  onMounted(() => {
    const q = route.query;
    if (typeof q.search === "string") filters.search = q.search;
    if (typeof q.platform_id === "string" && /^\d+$/.test(q.platform_id))
      filters.platform_id = Number(q.platform_id);
    if (typeof q.model_version === "string")
      filters.model_version = q.model_version;
    if (typeof q.start === "string") filters.start = q.start;
    if (typeof q.end === "string") filters.end = q.end;
    if (typeof q.group === "string") filters.group = q.group;
    if (
      q.status === "open" ||
      q.status === "uncertain" ||
      q.status === "conflict" ||
      q.status === "confirmed" ||
      q.status === "revoked" ||
      q.status === "recognized"
    )
      filters.status = q.status;
    if (q.last_scan === "true") filters.last_scan = true;
    if (q.sort === "date") sort.value = "date";
    if (q.limit === "100") pageSize.value = 100;
    void loadPage();
  });
  onBeforeUnmount(() => {
    disposed = true;
    clearTimeout(debounceTimer);
    clearTimeout(pollTimer);
  });
  return {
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
  };
}
