import type { ProviderMediaRefreshOutcome } from "@/__generated__";
import { providerMediaOutcomeMessage } from "@/v2/utils/providerMediaOutcomes";

type Translate = (key: string, values?: { n: number }) => string;
type MatchRefresh = { providerMediaOutcomes: ProviderMediaRefreshOutcome[] };

/** Keep the match confirmation readable when provider-media publication ran. */
export function matchSuccessMessage(
  refresh: MatchRefresh,
  t: Translate,
): string {
  return (
    providerMediaOutcomeMessage(refresh.providerMediaOutcomes, t) ??
    t("rom.rom-updated-successfully")
  );
}
