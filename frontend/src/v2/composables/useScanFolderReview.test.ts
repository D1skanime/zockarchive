import axios from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { effectScope, ref } from "vue";
import {
  getFolderInventory,
  postFolderDecision,
  revokeFolderDecision,
} from "@/v2/data/scanFolderReview";
import { useScanFolderReview } from "./useScanFolderReview";

vi.mock("@/v2/data/scanFolderReview", () => ({
  getFolderInventory: vi.fn(),
  postFolderDecision: vi.fn(),
  revokeFolderDecision: vi.fn(),
}));
vi.mock("@/v2/utils/uuid", () => ({ createUuid: () => "request-1" }));
const item = {
  work_id: 7,
  relative_path: "Example/Game",
  fingerprint: "a".repeat(64),
  reason: "possible_multidisc",
  entries: 12,
  has_directories: false,
  defer_allowed: true,
  affected_cases: [],
  affected_cases_truncated: false,
  decision_id: 4,
  decision: "single_game" as const,
};
function inventory(overrides = {}) {
  return {
    run_id: "b".repeat(64),
    generation: 1,
    mapping_id: 12,
    mapping_revision: 1,
    scope: "Example/Game",
    selected_file: null,
    expires_at: "2030-01-01T00:00:00Z",
    status: "complete" as const,
    complete: true,
    entry_count: 12,
    next_case: null,
    cases: [item],
    candidates: [],
    candidate_continuation: null,
    pending_reason: "",
    ...overrides,
  };
}
const binding = () => ({ mappingId: 12, revision: 1, scope: "Example/Game" });
beforeEach(() => vi.resetAllMocks());

describe("folder inventory workflow", () => {
  it("reuses the request key while pending and refreshes after revocation", async () => {
    vi.mocked(getFolderInventory)
      .mockResolvedValueOnce(inventory())
      .mockResolvedValueOnce(
        inventory({ cases: [{ ...item, decision_id: null, decision: null }] }),
      );
    vi.mocked(revokeFolderDecision)
      .mockResolvedValueOnce({ outcome: "pending", decision_id: 4 })
      .mockResolvedValueOnce({ outcome: "revoked", decision_id: 4 });
    const scope = effectScope();
    const review = scope.run(() => useScanFolderReview(ref(binding())))!;
    await review.load();
    await review.revoke(item);
    expect(revokeFolderDecision).toHaveBeenCalledTimes(2);
    expect(
      vi
        .mocked(revokeFolderDecision)
        .mock.calls.map(([, body]) => body.request_key),
    ).toEqual(["request-1", "request-1"]);
    expect(vi.mocked(revokeFolderDecision).mock.calls[0][1]).toMatchObject({
      mapping_id: 12,
      revision: 1,
      generation: 1,
      work_id: 7,
      fingerprint: item.fingerprint,
    });
    expect(vi.mocked(getFolderInventory).mock.calls[1][0]).not.toHaveProperty(
      "run_id",
    );
    expect(review.cases.value[0].decision_id).toBeNull();
    scope.stop();
  });
  it("keeps inventory for deferral and refuses an unknown fingerprint", async () => {
    vi.mocked(getFolderInventory).mockResolvedValue(inventory());
    vi.mocked(postFolderDecision).mockResolvedValue({
      outcome: "later",
      decision_id: null,
    });
    const scope = effectScope();
    const review = scope.run(() => useScanFolderReview(ref(binding())))!;
    await review.load();
    await review.choose({ ...item, fingerprint: "outdated" }, "single_game");
    expect(postFolderDecision).not.toHaveBeenCalled();
    await review.defer(item);
    expect(vi.mocked(getFolderInventory).mock.calls[1][0]).toMatchObject({
      run_id: "b".repeat(64),
      generation: 1,
    });
    scope.stop();
  });
  it("discards a previous platform and its late response", async () => {
    let resolve!: (value: ReturnType<typeof inventory>) => void;
    vi.mocked(getFolderInventory).mockImplementationOnce(
      () =>
        new Promise((done) => {
          resolve = done;
        }),
    );
    const active = ref(binding());
    const scope = effectScope();
    const review = scope.run(() => useScanFolderReview(active))!;
    const request = review.load();
    active.value = { mappingId: 3, revision: 2, scope: "Other" };
    resolve(inventory());
    await request;
    expect(review.inventory.value).toBeNull();
    expect(review.cases.value).toEqual([]);
    expect(review.loading.value).toBe(false);
    scope.stop();
  });
  it("reports stale decisions and discards the outdated capability", async () => {
    vi.mocked(getFolderInventory).mockResolvedValue(inventory());
    vi.mocked(postFolderDecision).mockRejectedValue(
      new axios.AxiosError("conflict", undefined, undefined, undefined, {
        status: 409,
        statusText: "Conflict",
        headers: {},
        config: {} as never,
        data: {},
      }),
    );
    const scope = effectScope();
    const review = scope.run(() => useScanFolderReview(ref(binding())))!;
    await review.load();
    await review.choose(item, "single_game");
    expect(review.error.value).toBe("stale");
    expect(review.inventory.value).toBeNull();
    expect(review.pending.value).toBeNull();
    scope.stop();
  });
});
