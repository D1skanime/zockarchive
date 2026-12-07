import type { DetailedRom } from "@/stores/roms";
import {
  createClassicMatchPayload,
  isUnchangedClassicMatchPayload,
} from "@/v2/components/MatchRom/classicMatch";
import type {
  ConfirmPayload,
  MatchSearchRom,
} from "@/v2/components/MatchRom/types";
import {
  useOwnedMediaRefresh,
  type OwnedMediaRefreshSettlement,
} from "@/v2/composables/useOwnedMediaRefresh";
import { useScanReplacementRecovery } from "@/v2/composables/useScanReplacementRecovery";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import type { SimpleRom } from "@/v2/data/adapters/legacy/stores/roms";

type ClassicMatchUpdateOptions = {
  targetRom: SimpleRom;
  matchedRom: MatchSearchRom;
  cover: ConfirmPayload["cover"];
  metadataLocale: string;
  expectedVersion?: string;
  isCurrent: () => boolean;
  onScanReplacementRecovered: (rom: SimpleRom, expectedVersion: string) => void;
};

/** Submit a classic match and retry only after the API-classified scan replacement. */
export function useClassicMatchUpdate() {
  const { refreshOwnedMedia } = useOwnedMediaRefresh();
  const { recoverScanReplacement } = useScanReplacementRecovery();

  async function submitClassicMatch({
    targetRom,
    matchedRom,
    cover,
    metadataLocale,
    expectedVersion,
    isCurrent,
    onScanReplacementRecovered,
  }: ClassicMatchUpdateOptions): Promise<OwnedMediaRefreshSettlement | null> {
    const updatedRom = createClassicMatchPayload(targetRom, matchedRom, cover);
    if (isUnchangedClassicMatchPayload(targetRom, updatedRom)) {
      return refreshOwnedMedia(
        targetRom.id,
        expectedVersion ?? targetRom.updated_at,
      );
    }

    try {
      return {
        status: "success",
        rom: (
          await romApi.updateRom({
            rom: updatedRom,
            metadataLocale,
            expectedVersion,
          })
        ).data as DetailedRom,
        providerMediaOutcomes: [],
      };
    } catch (error: unknown) {
      const recovery = await recoverScanReplacement(targetRom.id, error);
      if (recovery.status === "recovery-failed") {
        console.error("Match ROM canonical refresh failed", recovery.error);
      }
      if (recovery.status !== "recovered") throw error;
      if (!isCurrent()) return null;

      onScanReplacementRecovered(recovery.rom, recovery.expectedVersion);
      const retryRom = createClassicMatchPayload(
        recovery.rom,
        matchedRom,
        cover,
      );
      return {
        status: "success",
        rom: (
          await romApi.updateRom({
            rom: retryRom,
            metadataLocale,
            expectedVersion: recovery.expectedVersion,
          })
        ).data as DetailedRom,
        providerMediaOutcomes: [],
      };
    }
  }

  return { submitClassicMatch };
}
