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
  translate: (key: string, values?: { n: number }) => string;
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
  const lastOutcomeType = ref<"success" | "warning" | null>(null);
  const lastFailure = ref<string | null>(null);

  function terminalFailureMessage(terminal: OperationResult): string {
    const cause = terminal.confirmed?.cause_code;
    if (cause?.startsWith("source_") || cause === "mapping_changed")
      return options.translate("scan.recovery-cause-source");
    if (cause?.startsWith("provider_media_"))
      return options.translate("scan.provider-media-provider_failure", {
        n: 1,
      });
    return options.translate("scan.recovery-failed");
  }

  async function refresh(rom: SimpleRom): Promise<boolean> {
    if (refreshingMedia.value) return false;
    refreshingMedia.value = true;
    lastOutcome.value = null;
    lastOutcomeType.value = null;
    lastFailure.value = null;
    try {
      const operation = await options.startOperation(rom);
      if (
        operation.status === "failed" ||
        operation.status === "permission-denied"
      ) {
        lastFailure.value = options.errorMessage(options.actionError.value);
        options.notify.error(lastFailure.value);
        return false;
      }
      return await settle(operation.operationId, rom.id);
    } catch (error) {
      lastFailure.value = options.errorMessage(error);
      options.notify.error(lastFailure.value);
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
      lastFailure.value = options.errorMessage(error);
      options.notify.error(lastFailure.value);
      return false;
    }

    const providerMessage = providerMediaOutcomeMessageFromStats(
      terminal.confirmed?.scan_stats,
      options.translate,
    );
    if (terminal.status === "completed") {
      lastOutcome.value =
        providerMessage ?? options.translate("scan.recovery-completed");
      lastOutcomeType.value = "success";
      options.notify.success(lastOutcome.value);
      return true;
    } else if (terminal.status === "completed-with-warnings") {
      lastOutcome.value =
        providerMessage ??
        options.translate("scan.recovery-completed-with-warnings");
      lastOutcomeType.value = "warning";
      options.notify.warning(lastOutcome.value);
      return true;
    } else if (terminal.status === "permission-denied") {
      lastFailure.value = options.translate("scan.recovery-cause-permission");
      options.notify.error(lastFailure.value);
    } else {
      lastFailure.value = terminalFailureMessage(terminal);
      options.notify.error(lastFailure.value);
    }
    return false;
  }

  return {
    lastOutcome,
    lastOutcomeType,
    lastFailure,
    refreshingMedia,
    refresh,
  };
}
