import { describe, expect, it } from "vitest";
import {
  providerMediaOutcomeMessage,
  providerMediaOutcomeMessageFromResponse,
  providerMediaOutcomeMessageFromStats,
} from "./providerMediaOutcomes";

const translate = (key: string, values?: { n: number }) =>
  `${key}:${values?.n ?? 0}`;

describe("providerMediaOutcomes", () => {
  it("formats every server outcome in the stable user-facing order", () => {
    expect(
      providerMediaOutcomeMessage(
        [
          {
            role: "hero",
            provider: "sgdb",
            outcome: "provider_failure",
            count: 2,
          },
          { role: "cover", provider: "igdb", outcome: "added", count: 1 },
          { role: "cover", provider: "igdb", outcome: "duplicate", count: 3 },
          { role: "cover", provider: "igdb", outcome: "present", count: 4 },
          { role: "cover", provider: "igdb", outcome: "suppressed", count: 5 },
          {
            role: "cover",
            provider: "igdb",
            outcome: "missing_association",
            count: 6,
          },
        ],
        translate,
      ),
    ).toBe(
      "scan.provider-media-added:1 · scan.provider-media-present:4 · scan.provider-media-suppressed:5 · scan.provider-media-duplicate:3 · scan.provider-media-missing_association:6 · scan.provider-media-provider_failure:2",
    );
  });

  it("decodes direct responses and scan counters without exposing URLs", () => {
    expect(providerMediaOutcomeMessageFromResponse({}, translate)).toBeNull();
    expect(
      providerMediaOutcomeMessageFromResponse(
        {
          data: {
            provider_media_outcomes: [
              { role: "hero", provider: "sgdb", outcome: "added", count: 2 },
            ],
          },
        },
        translate,
      ),
    ).toBe("scan.provider-media-added:2");
    expect(
      providerMediaOutcomeMessageFromStats(
        { provider_media_present: 2, provider_media_provider_failure: 1 },
        translate,
      ),
    ).toBe(
      "scan.provider-media-present:2 · scan.provider-media-provider_failure:1",
    );
  });
});
