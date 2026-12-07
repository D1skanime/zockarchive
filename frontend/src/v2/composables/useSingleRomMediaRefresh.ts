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
  const lastOutcome = ref<string | null>(null);

  async function refresh(rom: SimpleRom): Promise<boolean> {
    if (refreshingMedia.value) return false;
    refreshingMedia.value = true;
    lastOutcome.value = null;
    try {
      const operation = await options.startOperation(rom);
      if (
        operation.status === "failed" ||
        operation.status === "permission-denied"
      ) {
        options.notify.error(options.errorMessage(options.actionError.value));
        return false;
      }
      return await settle(operation.operationId, rom.id);
    } catch (error) {
      options.notify.error(options.errorMessage(error));
      return false;
    } finally {
      refreshingMedia.value = false;
    }
  }

  async function settle(operationId: string, romId: number): Promise<boolean> {
    const terminal = await options.waitForTerminal(operationId);
    try {
      options.applyCanonicalRom(await options.refreshRom(romId));
    } catch (error) {
      options.notify.error(options.errorMessage(error));
      return false;
    }

    const providerMessage = providerMediaOutcomeMessageFromStats(
      terminal.confirmed?.scan_stats,
      options.translate,
    );
    if (terminal.status === "completed") {
      lastOutcome.value =
        providerMessage ?? options.translate("scan.recovery-completed");
      options.notify.success(lastOutcome.value);
      return true;
    } else if (terminal.status === "completed-with-warnings") {
      lastOutcome.value =
        providerMessage ??
        options.translate("scan.recovery-completed-with-warnings");
      options.notify.warning(lastOutcome.value);
      return true;
    } else if (terminal.status === "permission-denied") {
      options.notify.error(options.translate("scan.recovery-cause-permission"));
    } else {
      options.notify.error(options.translate("scan.recovery-failed"));
    }
    return false;
  }

  return { lastOutcome, refreshingMedia, refresh };
}
