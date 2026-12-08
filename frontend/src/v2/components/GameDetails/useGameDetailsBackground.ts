import { computed, ref, watch, type ComputedRef, type Ref } from "vue";
import { useBackgroundArt } from "@/v2/composables/useBackgroundArt";
import type { BackgroundAudioTrack } from "@/v2/composables/useBackgroundAudio";
import { useBackgroundAudio } from "@/v2/composables/useBackgroundAudio";
import {
  scheduleBackgroundRotation,
  selectedBackgroundAudioTracks,
} from "@/v2/composables/useGameDetailsMedia";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

type UseGameDetailsBackgroundOptions = {
  currentRom: Readonly<Ref<DetailedRom | null>>;
  fallback: ComputedRef<string | null>;
  isActiveDetailsRoute: ComputedRef<boolean>;
  reducedMotion: Readonly<Ref<boolean>>;
  heroVisible: ComputedRef<boolean>;
};

export function useGameDetailsBackground({
  currentRom,
  fallback,
  isActiveDetailsRoute,
  reducedMotion,
  heroVisible,
}: UseGameDetailsBackgroundOptions) {
  const setGlobalBackground = useBackgroundArt();
  const backgroundAudio = useBackgroundAudio();
  const localBackground = ref<string | null>(null);
  const selectedBackgrounds = computed(() => {
    const rom = currentRom.value;
    if (!rom) return [];
    const mediaById = new Map(
      (rom.owned_media ?? []).map((item) => [item.id, item]),
    );
    return (rom.owned_media_placements ?? [])
      .filter((placement) => placement.surface === "background")
      .toSorted((a, b) => a.position - b.position)
      .flatMap((placement) => {
        const media = mediaById.get(placement.media_id);
        return media?.owned_path
          ? [
              `/api/roms/${rom.id}/media/${media.id}/content?v=${rom.updated_at}`,
            ]
          : [];
      });
  });
  const selectedBackgroundAudio = computed<BackgroundAudioTrack[]>(() =>
    currentRom.value ? selectedBackgroundAudioTracks(currentRom.value) : [],
  );

  watch(
    [
      selectedBackgrounds,
      fallback,
      isActiveDetailsRoute,
      reducedMotion,
      heroVisible,
    ],
    (
      [backgrounds, fallbackUrl, isDetailsRoute, motionReduced, hasHero],
      _previous,
      onCleanup,
    ) => {
      if (!isDetailsRoute) {
        localBackground.value = null;
        setGlobalBackground(fallbackUrl);
        return;
      }
      if (hasHero) {
        setGlobalBackground(null);
        onCleanup(
          scheduleBackgroundRotation(
            backgrounds,
            fallbackUrl,
            !motionReduced,
            (url) => {
              localBackground.value = url;
            },
          ),
        );
        return;
      }
      localBackground.value = null;
      onCleanup(
        scheduleBackgroundRotation(
          backgrounds,
          fallbackUrl,
          !motionReduced,
          setGlobalBackground,
        ),
      );
    },
    { immediate: true },
  );

  watch(
    [selectedBackgroundAudio, isActiveDetailsRoute],
    ([tracks, isDetailsRoute], _previous, onCleanup) => {
      backgroundAudio.stop();
      if (!isDetailsRoute) return;
      backgroundAudio.playRandom(tracks);
      onCleanup(() => backgroundAudio.stop());
    },
    { immediate: true },
  );

  const lowerBackgroundStyle = computed(() =>
    localBackground.value
      ? { backgroundImage: `url('${localBackground.value}')` }
      : undefined,
  );
  return { lowerBackgroundStyle, selectedBackgrounds, selectedBackgroundAudio };
}
