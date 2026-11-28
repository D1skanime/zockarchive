import { beforeEach, describe, expect, it, vi } from "vitest";
import type { SimpleRom } from "@/v2/data/adapters/legacy/stores/roms";
import { useClassicMatchUpdate } from ".";

const mocks = vi.hoisted(() => ({
  recoverScanReplacement: vi.fn(),
  refreshOwnedMedia: vi.fn(),
  updateRom: vi.fn(),
}));

vi.mock("@/v2/composables/useOwnedMediaRefresh", () => ({
  useOwnedMediaRefresh: () => ({ refreshOwnedMedia: mocks.refreshOwnedMedia }),
}));
vi.mock("@/v2/composables/useScanReplacementRecovery", () => ({
  useScanReplacementRecovery: () => ({
    recoverScanReplacement: mocks.recoverScanReplacement,
  }),
}));
vi.mock("@/v2/data/adapters/legacy/services/api/rom", () => ({
  default: { updateRom: mocks.updateRom },
}));

const target = {
  id: 41,
  name: "Uncharted",
  updated_at: "2026-11-27T10:00:00Z",
  manual_metadata: { name: "Manual title" },
} as unknown as SimpleRom;
const replacement = {
  ...target,
  updated_at: "2026-11-27T10:01:00Z",
};
const matched = {
  name: "Uncharted: Drake's Fortune",
  platform_id: 9,
  is_unidentified: false,
  is_identified: true,
  igdb_id: 123,
};

describe("useClassicMatchUpdate", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("rebuilds the retained match choice once against the canonical scan replacement", async () => {
    const conflict = new Error("stale");
    const recovered = vi.fn();
    mocks.updateRom
      .mockRejectedValueOnce(conflict)
      .mockResolvedValueOnce({ data: { id: target.id, name: matched.name } });
    mocks.recoverScanReplacement.mockResolvedValue({
      status: "recovered",
      rom: replacement,
      expectedVersion: replacement.updated_at,
    });

    const result = await useClassicMatchUpdate().submitClassicMatch({
      targetRom: target,
      matchedRom: matched,
      cover: undefined,
      metadataLocale: "de",
      expectedVersion: target.updated_at,
      isCurrent: () => true,
      onScanReplacementRecovered: recovered,
    });

    expect(mocks.recoverScanReplacement).toHaveBeenCalledWith(
      target.id,
      conflict,
    );
    expect(recovered).toHaveBeenCalledWith(replacement, replacement.updated_at);
    expect(mocks.updateRom).toHaveBeenCalledTimes(2);
    expect(mocks.updateRom.mock.calls[1][0]).toMatchObject({
      metadataLocale: "de",
      expectedVersion: replacement.updated_at,
      rom: { name: matched.name, igdb_id: matched.igdb_id },
    });
    expect(result).toMatchObject({ status: "success", rom: { id: target.id } });
  });

  it("does not retry after navigation away or a non-recoverable conflict", async () => {
    mocks.updateRom.mockRejectedValue(new Error("competing change"));
    mocks.recoverScanReplacement.mockResolvedValue({
      status: "recovered",
      rom: replacement,
      expectedVersion: replacement.updated_at,
    });

    await expect(
      useClassicMatchUpdate().submitClassicMatch({
        targetRom: target,
        matchedRom: matched,
        cover: undefined,
        metadataLocale: "de",
        isCurrent: () => false,
        onScanReplacementRecovered: vi.fn(),
      }),
    ).resolves.toBeNull();
    expect(mocks.updateRom).toHaveBeenCalledTimes(1);

    mocks.recoverScanReplacement.mockResolvedValue({
      status: "not-scan-replacement",
    });
    await expect(
      useClassicMatchUpdate().submitClassicMatch({
        targetRom: target,
        matchedRom: matched,
        cover: undefined,
        metadataLocale: "de",
        isCurrent: () => true,
        onScanReplacementRecovered: vi.fn(),
      }),
    ).rejects.toThrow("competing change");
  });
});
