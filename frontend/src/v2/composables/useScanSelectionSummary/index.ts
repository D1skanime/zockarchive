import { computed, type ComputedRef, type Ref } from "vue";
import type { MetadataOption } from "@/v2/data/adapters/legacy/stores/heartbeat";

type Translate = (key: string, values?: { count: number }) => string;

type ScanSelectionSummaryOptions = {
  generalProviders: ComputedRef<MetadataOption[]>;
  specificProviders: ComputedRef<MetadataOption[]>;
  effectiveMetadataSources: ComputedRef<MetadataOption[]>;
  platformsToScan: Ref<string[]>;
  sortedPlatforms: ComputedRef<unknown[]>;
  t: Translate;
};

export function useScanSelectionSummary({
  generalProviders,
  specificProviders,
  effectiveMetadataSources,
  platformsToScan,
  sortedPlatforms,
  t,
}: ScanSelectionSummaryOptions) {
  const enabledProviderCount = computed(
    () =>
      generalProviders.value.filter((provider) => !provider.disabled).length +
      specificProviders.value.filter((provider) => !provider.disabled).length,
  );
  const selectedPlatformCount = computed(() => platformsToScan.value.length);
  const selectedProviderCount = computed(
    () => effectiveMetadataSources.value.length,
  );

  function selectionLabel(selected: number, total: number): string {
    return selected === total && total > 0
      ? t("common.all")
      : t("settings.scan-priority-selected", { count: selected });
  }

  return {
    enabledProviderCount,
    selectedPlatformCount,
    selectedProviderCount,
    sortedPlatformCount: computed(() => sortedPlatforms.value.length),
    selectionLabel,
  };
}
