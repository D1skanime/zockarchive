import { ref, type Ref } from "vue";
import type { SimpleRom } from "@/v2/data/adapters/legacy/stores/roms";
import type { OperationResult } from "@/v2/data/contracts";
import { providerMediaOutcomeMessageFromStats } from "@/v2/utils/providerMediaOutcomes";

interface SingleRomMediaRefreshOptions<TCanonicalRom> {
  startOperation: (rom: SimpleRom) => Promise<OperationResult>;
  waitForTerminal: (operationId: string) => Promise<OperationResult>;
  refreshRom: (romId: number) => Promise<TCanonicalRom>;
  applyCanonicalRom: (rom: TCanonicalRom) => void;
  actionError: Readonly<Ref<string | null>>;
  errorMessage: (error: unknown) => string;
  translate: (key: string) => string;
  notify: {
    success: (message: string) => void;
    warning: (message: string) => void;
    error: (message: string) => void;
  };
}

/**
 * Starts the normal media-only operation for one detail ROM and reloads the
 * canonical version after it settles, so later media mutations retain their
 * optimistic-concurrency token.
 */
export function useSingleRomMediaRefresh<TCanonicalRom>(
  options: SingleRomMediaRefreshOptions<TCanonicalRom>,
) {
  const refreshingMedia = ref(false);

  async function refresh(rom: SimpleRom): Promise<boolean> {
    if (refreshingMedia.value) return false;
    refreshingMedia.value = true;
    try {
      const operation = await options.startOperation(rom);
      if (
        operation.status === "failed" ||
        operation.status === "permission-denied"
      ) {
        options.notify.error(options.errorMessage(options.actionError.value));
        return false;
      }
      void settle(operation.operationId, rom.id);
      return true;
    } catch (error) {
      options.notify.error(options.errorMessage(error));
      return false;
    } finally {
      refreshingMedia.value = false;
    }
  }

  async function settle(operationId: string, romId: number) {
    const terminal = await options.waitForTerminal(operationId);
    try {
      options.applyCanonicalRom(await options.refreshRom(romId));
    } catch (error) {
      options.notify.error(options.errorMessage(error));
      return;
    }

    const providerMessage = providerMediaOutcomeMessageFromStats(
      terminal.confirmed?.scan_stats,
      options.translate,
    );
    if (terminal.status === "completed") {
      options.notify.success(
        providerMessage ?? options.translate("scan.recovery-completed"),
      );
    } else if (terminal.status === "completed-with-warnings") {
      options.notify.warning(
        providerMessage ??
          options.translate("scan.recovery-completed-with-warnings"),
      );
    } else if (terminal.status === "permission-denied") {
      options.notify.error(options.translate("scan.recovery-cause-permission"));
    } else {
      options.notify.error(options.translate("scan.recovery-failed"));
    }
  }

  return { refreshingMedia, refresh };
}
