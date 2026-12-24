import axios from "axios";
import type { Ref } from "vue";
import { useSingleRomMediaRefresh } from "@/v2/composables/useSingleRomMediaRefresh";
import type { SimpleRom } from "@/v2/data/adapters/legacy/stores/roms";
import type { OperationResult } from "@/v2/data/contracts";

interface RefreshMetadataDialogMediaOptions<TCanonicalRom> {
  startOperation: (rom: SimpleRom) => Promise<OperationResult>;
  waitForTerminal: (operationId: string) => Promise<OperationResult>;
  refreshRom: (romId: number) => Promise<TCanonicalRom>;
  applyCanonicalRom: (rom: TCanonicalRom) => void;
  actionError: Readonly<Ref<string | null>>;
  translate: (key: string, values?: { n: number }) => string;
  notify: {
    success: (message: string) => void;
    warning: (message: string) => void;
    error: (message: string) => void;
  };
}

/**
 * Connects the refresh dialog to the shared one-ROM media operation while
 * keeping request error normalization local to the dialog feature.
 */
export function useRefreshMetadataDialogMedia<TCanonicalRom>(
  options: RefreshMetadataDialogMediaOptions<TCanonicalRom>,
) {
  const errorMessage = (error: unknown): string => {
    if (axios.isAxiosError(error)) {
      const detail = error.response?.data?.detail;
      if (typeof detail === "string" && detail) return detail;
      return error.message;
    }

    return error instanceof Error
      ? error.message
      : options.translate("common.error");
  };

  return useSingleRomMediaRefresh({
    ...options,
    errorMessage,
  });
}
