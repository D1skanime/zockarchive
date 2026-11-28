import axios from "axios";
import type { RomVersionConflictDetail } from "@/__generated__";
import storeRoms, {
  type SimpleRom,
} from "@/v2/data/adapters/legacy/stores/roms";

export type ScanReplacementRecovery =
  | { status: "not-scan-replacement" }
  | { status: "recovered"; rom: SimpleRom; expectedVersion: string }
  | { status: "recovery-failed"; error: unknown };

function getScanReplacementConflict(
  error: unknown,
): RomVersionConflictDetail | null {
  if (!axios.isAxiosError<{ detail?: RomVersionConflictDetail }>(error)) {
    return null;
  }
  if (error.response?.status !== 409) return null;

  const detail = error.response.data?.detail;
  return detail?.code === "scan_replaced_version" &&
    typeof detail.canonical_version === "string"
    ? detail
    : null;
}

/** Recover only the exact scan transition that the API explicitly approved. */
export function useScanReplacementRecovery() {
  const romsStore = storeRoms();

  async function recoverScanReplacement(
    romId: number,
    error: unknown,
  ): Promise<ScanReplacementRecovery> {
    const conflict = getScanReplacementConflict(error);
    if (!conflict) return { status: "not-scan-replacement" };

    try {
      const canonicalRom = await romsStore.refreshRom(romId);
      if (canonicalRom.updated_at !== conflict.canonical_version) {
        return { status: "not-scan-replacement" };
      }
      return {
        status: "recovered",
        rom: canonicalRom,
        expectedVersion: conflict.canonical_version,
      };
    } catch (refreshError: unknown) {
      return { status: "recovery-failed", error: refreshError };
    }
  }

  return { recoverScanReplacement };
}
