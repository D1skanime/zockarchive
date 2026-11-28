import { describe, expect, it } from "vitest";
import { computed, ref } from "vue";
import type { MetadataOption } from "@/v2/data/adapters/legacy/stores/heartbeat";
import { useScanSelectionSummary } from ".";

const translate = (key: string, values?: { count: number }) =>
  values ? `${key}:${values.count}` : key;

const provider = (value: string, disabled = ""): MetadataOption => ({
  name: value,
  value,
  logo_path: "",
  disabled,
});

describe("useScanSelectionSummary", () => {
  it("counts only selectable providers and reports a complete selection", () => {
    const platformsToScan = ref(["ps3", "pc"]);
    const summary = useScanSelectionSummary({
      generalProviders: computed(() => [
        provider("igdb"),
        provider("disabled", "not configured"),
      ]),
      specificProviders: computed(() => [provider("screenscraper")]),
      effectiveMetadataSources: computed(() => [
        provider("igdb"),
        provider("screenscraper"),
      ]),
      platformsToScan,
      sortedPlatforms: computed(() => ["ps3", "pc"]),
      t: translate,
    });

    expect(summary.enabledProviderCount.value).toBe(2);
    expect(summary.selectedProviderCount.value).toBe(2);
    expect(summary.selectedPlatformCount.value).toBe(2);
    expect(summary.sortedPlatformCount.value).toBe(2);
    expect(summary.selectionLabel(2, 2)).toBe("common.all");
  });

  it("keeps an empty or partial choice explicit", () => {
    const summary = useScanSelectionSummary({
      generalProviders: computed(() => []),
      specificProviders: computed(() => []),
      effectiveMetadataSources: computed(() => []),
      platformsToScan: ref([]),
      sortedPlatforms: computed(() => ["ps3", "pc"]),
      t: translate,
    });

    expect(summary.selectionLabel(0, 2)).toBe(
      "settings.scan-priority-selected:0",
    );
    expect(summary.selectionLabel(1, 2)).toBe(
      "settings.scan-priority-selected:1",
    );
  });
});
