import { AxiosError } from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { nextTick, reactive } from "vue";
import { communityErrorKey } from "@/v2/components/Community/communityError";
import { normalizedFilterKey } from "@/v2/components/Community/selectionFilterKey";
import { useCommunityPagination } from "@/v2/components/Community/useCommunityPagination";

const routing = vi.hoisted(() => ({
  route: { query: {} as Record<string, string | undefined> },
  replace: vi.fn(),
}));
vi.mock("vue-router", () => ({
  useRoute: () => routing.route,
  useRouter: () => ({ replace: routing.replace }),
}));

function conflict(detail: string): AxiosError {
  return new AxiosError("conflict", undefined, undefined, undefined, {
    status: 409,
    statusText: "Conflict",
    headers: {},
    config: { headers: {} } as never,
    data: { detail },
  });
}

describe("community error handling", () => {
  it.each([
    ["selection_quota_exceeded", "community.selection-quota"],
    ["selection_limit_exceeded", "community.selection-limit"],
    ["selection_generation_changed", "community.stale"],
    ["identity_conflict_index_not_ready", "intelligence.unavailable"],
    ["unexpected", "intelligence.load-error"],
  ])("maps %s to %s", (detail, expected) => {
    expect(communityErrorKey(conflict(detail))).toBe(expected);
  });
  it("does not reveal arbitrary server details", () => {
    expect(communityErrorKey(new Error("private context"))).toBe(
      "intelligence.load-error",
    );
  });
});

describe("selection filters", () => {
  it("normalizes provider aliases and equivalent timestamps", () => {
    const first = normalizedFilterKey("conflict", "sample", {
      provider: "ScreenScraper",
      since: "2026-01-01T01:00:00+01:00",
    });
    const second = normalizedFilterKey("conflict", "sample", {
      provider: "ss",
      since: "2026-01-01T00:00:00Z",
      sort: "newest",
    });
    expect(first).toBe(second);
    expect(first).not.toBe(
      normalizedFilterKey("conflict", "other", {
        provider: "ss",
        since: "2026-01-01T00:00:00Z",
      }),
    );
  });
});

describe("server pagination", () => {
  beforeEach(() => {
    routing.route.query = { preserved: "yes" };
    routing.replace.mockReset();
  });
  it("navigates by cursor and preserves other query values", () => {
    const pagination = useCommunityPagination(
      "cursor",
      () => "filter",
      () => "next",
    );
    pagination.nextPage();
    expect(routing.replace).toHaveBeenLastCalledWith({
      query: { preserved: "yes", cursor: "next" },
    });
    expect(pagination.previousCursors.value).toEqual([""]);
    routing.route.query.cursor = "next";
    pagination.previousPage();
    expect(routing.replace).toHaveBeenLastCalledWith({
      query: { preserved: "yes", cursor: undefined },
    });
    pagination.firstPage();
    expect(pagination.previousCursors.value).toEqual([]);
  });
  it("does not navigate without a next cursor and resets the trail when filters change", async () => {
    const filter = reactive({ value: "first" });
    const pagination = useCommunityPagination(
      "cursor",
      () => filter.value,
      () => null,
    );
    pagination.nextPage();
    expect(routing.replace).not.toHaveBeenCalled();
    pagination.previousCursors.value = ["old"];
    filter.value = "second";
    await nextTick();
    expect(pagination.previousCursors.value).toEqual([]);
  });
});
