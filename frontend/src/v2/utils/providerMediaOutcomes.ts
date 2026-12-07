import type { ProviderMediaRefreshOutcome } from "@/__generated__";

type Translate = (key: string, values?: { n: number }) => string;
type ProviderMediaResponse = {
  data?: { provider_media_outcomes?: ProviderMediaRefreshOutcome[] };
};

export type ProviderMediaOutcome = ProviderMediaRefreshOutcome["outcome"];

const OUTCOMES: ProviderMediaOutcome[] = [
  "added",
  "present",
  "suppressed",
  "duplicate",
  "missing_association",
  "provider_failure",
];

/** Build a localized, URL-free publication summary from API or scan outcomes. */
export function providerMediaOutcomeMessage(
  outcomes: readonly ProviderMediaRefreshOutcome[] | undefined,
  t: Translate,
): string | null {
  if (!outcomes?.length) return null;
  const totals = new Map<ProviderMediaOutcome, number>();
  for (const item of outcomes) {
    totals.set(item.outcome, (totals.get(item.outcome) ?? 0) + item.count);
  }
  const messages = OUTCOMES.flatMap((outcome) => {
    const count = totals.get(outcome);
    return count ? [t(`scan.provider-media-${outcome}`, { n: count })] : [];
  });
  return messages.length ? messages.join(" · ") : null;
}

/** Read the generated direct-refresh response without coupling callers to Axios. */
export function providerMediaOutcomeMessageFromResponse(
  response: unknown,
  t: Translate,
): string | null {
  const outcomes = (response as ProviderMediaResponse | undefined)?.data
    ?.provider_media_outcomes;
  return providerMediaOutcomeMessage(outcomes, t);
}

/** Rehydrate media-only scan counters as the same user-facing outcome summary. */
export function providerMediaOutcomeMessageFromStats(
  stats: Record<string, number> | undefined,
  t: Translate,
): string | null {
  if (!stats) return null;
  const outcomes = OUTCOMES.flatMap((outcome) => {
    const count = stats[`provider_media_${outcome}`];
    return count
      ? [
          {
            role: "cover" as const,
            provider: "scan",
            outcome,
            count,
          },
        ]
      : [];
  });
  return providerMediaOutcomeMessage(outcomes, t);
}
