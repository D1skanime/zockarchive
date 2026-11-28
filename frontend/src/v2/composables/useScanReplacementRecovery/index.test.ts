import { beforeEach, describe, expect, it, vi } from "vitest";
import { useScanReplacementRecovery } from ".";

const mocks = vi.hoisted(() => ({
  refreshRom: vi.fn(),
}));

vi.mock("@/v2/data/adapters/legacy/stores/roms", () => ({
  default: () => ({ refreshRom: mocks.refreshRom }),
}));

const version = "2026-11-27T10:01:00Z";
const rom = { id: 41, updated_at: version, name: "Uncharted" };

function scanReplacementError(canonicalVersion = version) {
  return {
    isAxiosError: true,
    response: {
      status: 409,
      data: {
        detail: {
          code: "scan_replaced_version",
          canonical_version: canonicalVersion,
        },
      },
    },
  };
}

describe("useScanReplacementRecovery", () => {
  beforeEach(() => {
    mocks.refreshRom.mockReset();
  });

  it("refreshes once and returns only the API-approved canonical version", async () => {
    mocks.refreshRom.mockResolvedValue(rom);

    await expect(
      useScanReplacementRecovery().recoverScanReplacement(
        rom.id,
        scanReplacementError(),
      ),
    ).resolves.toEqual({
      status: "recovered",
      rom,
      expectedVersion: version,
    });
    expect(mocks.refreshRom).toHaveBeenCalledWith(rom.id);
  });

  it("does not retry ordinary conflicts or a superseded canonical record", async () => {
    mocks.refreshRom.mockResolvedValue({ ...rom, updated_at: "newer-version" });
    const recovery = useScanReplacementRecovery();

    await expect(
      recovery.recoverScanReplacement(rom.id, {
        isAxiosError: true,
        response: { status: 409 },
      }),
    ).resolves.toEqual({ status: "not-scan-replacement" });
    await expect(
      recovery.recoverScanReplacement(rom.id, scanReplacementError()),
    ).resolves.toEqual({ status: "not-scan-replacement" });
  });

  it("keeps a refresh failure separate from the original conflict", async () => {
    const failure = new Error("refresh failed");
    mocks.refreshRom.mockRejectedValue(failure);

    await expect(
      useScanReplacementRecovery().recoverScanReplacement(
        rom.id,
        scanReplacementError(),
      ),
    ).resolves.toEqual({ status: "recovery-failed", error: failure });
  });
});
