import axios from "axios";
import { ref, watch, type MaybeRefOrGetter, toValue } from "vue";
import type { FolderDecisionRequest } from "@/__generated__/models/FolderDecisionRequest";
import type { FolderReviewCase } from "@/__generated__/models/FolderReviewCase";
import type { FolderReviewInventory } from "@/__generated__/models/FolderReviewInventory";
import {
  getFolderInventory,
  postFolderDecision,
  revokeFolderDecision,
} from "@/v2/data/scanFolderReview";
import { createUuid } from "@/v2/utils/uuid";

export type FolderReviewBinding = {
  mappingId: number;
  revision: number;
  scope: string;
};
type Choice = FolderDecisionRequest["decision"];
type Pending = { body: FolderDecisionRequest; revokeId?: number };

/** Owns the inventory capability and retains a single idempotent command while it is pending. */
export function useScanFolderReview(
  binding: MaybeRefOrGetter<FolderReviewBinding | null>,
) {
  const inventory = ref<FolderReviewInventory | null>(null);
  const cases = ref<FolderReviewCase[]>([]);
  const loading = ref(false);
  const error = ref<"failed" | "stale" | null>(null);
  const pending = ref<Pending | null>(null);
  const candidatePage = ref<FolderReviewInventory["candidates"]>([]);
  const candidateNext = ref<number[] | null>(null);
  const candidateHistory = ref<number[][]>([]);
  const candidateCursor = ref<number[]>([0, 0]);
  let controller: AbortController | undefined;
  let epoch = 0;

  function reset() {
    epoch++;
    controller?.abort();
    inventory.value = null;
    cases.value = [];
    pending.value = null;
    candidatePage.value = [];
    candidateNext.value = null;
    candidateHistory.value = [];
    candidateCursor.value = [0, 0];
    loading.value = false;
    error.value = null;
  }
  watch(() => JSON.stringify(toValue(binding)), reset, { flush: "sync" });

  async function fetchInventory(
    mode: "fresh" | "advance" | "page" | "current",
  ) {
    const current = toValue(binding);
    if (!current || loading.value || pending.value) return;
    const previous = inventory.value;
    if (mode !== "fresh" && !previous) return;
    const started = epoch;
    controller = new AbortController();
    loading.value = true;
    error.value = null;
    try {
      const result = await getFolderInventory(
        {
          mapping_id: current.mappingId,
          revision: current.revision,
          scope: current.scope,
          ...(mode !== "fresh" && previous
            ? { run_id: previous.run_id, generation: previous.generation }
            : {}),
          ...(mode === "advance" ? { advance: true } : {}),
          ...(mode === "page" && previous?.next_case != null
            ? { case_cursor: previous.next_case }
            : {}),
        },
        controller.signal,
      );
      if (started !== epoch) return;
      inventory.value = result;
      if (mode !== "page") {
        candidatePage.value = result.candidates;
        candidateNext.value = result.candidate_continuation;
        candidateHistory.value = [];
        candidateCursor.value = [0, 0];
      }
      cases.value =
        mode === "page" ? [...cases.value, ...result.cases] : result.cases;
    } catch (err) {
      if (started === epoch && !axios.isCancel(err))
        error.value =
          axios.isAxiosError(err) && err.response?.status === 409
            ? "stale"
            : "failed";
    } finally {
      if (started === epoch) loading.value = false;
    }
  }

  async function candidatePageAt(cursor: number[], backwards: boolean) {
    const current = toValue(binding),
      snapshot = inventory.value;
    if (!current || !snapshot || loading.value || pending.value) return;
    const started = epoch;
    controller = new AbortController();
    loading.value = true;
    error.value = null;
    try {
      const result = await getFolderInventory(
        {
          mapping_id: current.mappingId,
          revision: current.revision,
          scope: current.scope,
          run_id: snapshot.run_id,
          generation: snapshot.generation,
          work_cursor: cursor[0],
          observation_cursor: cursor[1],
        },
        controller.signal,
      );
      if (started !== epoch) return;
      if (!result.complete) {
        inventory.value = result;
        candidatePage.value = [];
        candidateNext.value = null;
        error.value = "stale";
        return;
      }
      if (backwards) candidateHistory.value.pop();
      else
        candidateHistory.value = [
          ...candidateHistory.value.slice(-99),
          candidateCursor.value,
        ];
      candidateCursor.value = cursor;
      candidatePage.value = result.candidates;
      candidateNext.value = result.candidate_continuation;
    } catch (err) {
      if (started === epoch && !axios.isCancel(err))
        error.value =
          axios.isAxiosError(err) && err.response?.status === 409
            ? "stale"
            : "failed";
    } finally {
      if (started === epoch) loading.value = false;
    }
  }

  async function resume() {
    const command = pending.value;
    if (!command || loading.value) return;
    const started = epoch;
    controller = new AbortController();
    loading.value = true;
    error.value = null;
    try {
      // Bound automatic continuation; the user can continue with the same key.
      for (let i = 0; i < 8; i++) {
        const result =
          command.revokeId == null
            ? await postFolderDecision(command.body, controller.signal)
            : await revokeFolderDecision(
                command.revokeId,
                (({ decision: _decision, ...body }) => body)(command.body),
                controller.signal,
              );
        if (started !== epoch) return;
        if (result.outcome !== "pending") {
          pending.value = null;
          loading.value = false;
          // Deferrals belong to this inventory, whereas durable decisions
          // invalidate it and require a fresh observation.
          await fetchInventory(
            (command.revokeId == null && command.body.decision === "later") ||
              result.outcome === "collection_continued"
              ? "current"
              : "fresh",
          );
          return;
        }
      }
    } catch (err) {
      if (started === epoch && !axios.isCancel(err)) {
        if (axios.isAxiosError(err) && err.response?.status === 409) {
          pending.value = null;
          inventory.value = null;
          cases.value = [];
          error.value = "stale";
        } else error.value = "failed";
      }
    } finally {
      if (started === epoch) loading.value = false;
    }
  }

  async function choose(
    item: FolderReviewCase,
    decision: Choice,
    revoke = false,
  ) {
    const current = toValue(binding),
      snapshot = inventory.value;
    if (
      !current ||
      !snapshot ||
      loading.value ||
      pending.value ||
      !cases.value.some(
        (c) => c.work_id === item.work_id && c.fingerprint === item.fingerprint,
      )
    )
      return;
    if (revoke && item.decision_id == null) return;
    pending.value = {
      body: {
        mapping_id: current.mappingId,
        revision: current.revision,
        run_id: snapshot.run_id,
        generation: snapshot.generation,
        work_id: item.work_id,
        fingerprint: item.fingerprint,
        request_key: createUuid(),
        decision,
      },
      ...(revoke ? { revokeId: item.decision_id! } : {}),
    };
    await resume();
  }
  function cancel() {
    reset();
  }
  return {
    inventory,
    cases,
    loading,
    error,
    pending,
    candidatePage,
    candidateNext,
    candidateHistory,
    nextCandidates: () =>
      candidateNext.value && candidatePageAt(candidateNext.value, false),
    previousCandidates: () =>
      candidateHistory.value.length &&
      candidatePageAt(
        candidateHistory.value[candidateHistory.value.length - 1],
        true,
      ),
    load: () => fetchInventory("fresh"),
    advance: () => fetchInventory("advance"),
    nextPage: () => fetchInventory("page"),
    choose,
    defer: (item: FolderReviewCase) => choose(item, "later"),
    revoke: (item: FolderReviewCase) => choose(item, "later", true),
    resume,
    cancel,
  };
}
