// useScanResultCoverArt — presentation state for live Scan result covers.
//
// Reuses the canonical useCoverArt contract: selected owned-media content wins,
// then its approved fallback. A procedural image is only used when neither is
// usable, so Scan does not revive suppressed media or create another resolver.
import { computed, ref, watch, type MaybeRefOrGetter, toValue } from "vue";
import { useCoverArt } from "@/v2/composables/useCoverArt";
import type { SimpleRom } from "@/v2/data/adapters/legacy/stores/roms";
import {
  getMissingCoverImage,
  getUnmatchedCoverImage,
} from "@/v2/utils/covers";

export function useScanResultCoverArt(rom: MaybeRefOrGetter<SimpleRom>) {
  const art = useCoverArt(rom, { forceStyle: "cover_path" });
  const source = ref<"primary" | "fallback" | "placeholder">("primary");
  const currentRom = computed(() => toValue(rom));

  const coverFor = computed(() => {
    if (source.value === "primary" && art.coverUrl.value)
      return art.coverUrl.value;
    if (source.value !== "placeholder" && art.fallbackUrl.value)
      return art.fallbackUrl.value;
    const value = currentRom.value;
    return value.is_identified
      ? getMissingCoverImage(value.name || value.fs_name)
      : getUnmatchedCoverImage(value.name || value.fs_name);
  });

  function onCoverError() {
    source.value =
      source.value === "primary" && art.fallbackUrl.value
        ? "fallback"
        : "placeholder";
  }

  watch(
    () => [currentRom.value.id, art.coverUrl.value, art.fallbackUrl.value],
    () => {
      source.value = "primary";
    },
  );

  return { coverFor, hasArtwork: art.hasArtwork, onCoverError };
}
