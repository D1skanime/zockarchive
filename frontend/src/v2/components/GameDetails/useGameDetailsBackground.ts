import { computed, nextTick, watch, type ComputedRef, type Ref } from "vue";
import {
  useBackgroundArt,
  useBackgroundArtFallbackSuppression,
  useBackgroundArtStart,
} from "@/v2/composables/useBackgroundArt";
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
  lowerElement: Readonly<Ref<HTMLElement | null>>;
};

const HERO_BACKGROUND_OVERLAP_PX = 20;

export function useGameDetailsBackground({
  currentRom,
  fallback,
  isActiveDetailsRoute,
  reducedMotion,
  heroVisible,
  lowerElement,
}: UseGameDetailsBackgroundOptions) {
  const setGlobalBackground = useBackgroundArt();
  const setFallbackSuppressed = useBackgroundArtFallbackSuppression();
  const setBackgroundArtStart = useBackgroundArtStart();
  const backgroundAudio = useBackgroundAudio();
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
      setFallbackSuppressed(isDetailsRoute && hasHero);
      onCleanup(() => setFallbackSuppressed(false));
      if (!isDetailsRoute) {
        setGlobalBackground(fallbackUrl);
        return;
      }
      if (hasHero) {
        onCleanup(
          scheduleBackgroundRotation(
            backgrounds,
            fallbackUrl,
            !motionReduced,
            setGlobalBackground,
          ),
        );
        return;
      }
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
    [isActiveDetailsRoute, heroVisible, lowerElement],
    ([isDetailsRoute, hasHero, element], _previous, onCleanup) => {
      if (!isDetailsRoute || !hasHero || !element) {
        setBackgroundArtStart(null);
        return;
      }

      let frame: number | null = null;
      let settlingFrames = 3;
      const updateStart = () => {
        frame = null;
        const start =
          element.getBoundingClientRect().top + HERO_BACKGROUND_OVERLAP_PX;
        // The lower section intentionally overlaps the Hero by this amount.
        // Ignore an intermediate placement below the viewport while the head
        // is still resolving its grid and media dimensions.
        if (start < window.innerHeight) setBackgroundArtStart(start);
        if (settlingFrames > 0) {
          settlingFrames -= 1;
          scheduleUpdate();
        }
      };
      const scheduleUpdate = () => {
        if (frame !== null) return;
        frame = window.requestAnimationFrame(updateStart);
      };
      const restartSettling = () => {
        settlingFrames = 3;
        scheduleUpdate();
      };
      const observer = new ResizeObserver(scheduleUpdate);

      observer.observe(element);
      window.addEventListener("resize", restartSettling, { passive: true });
      window.addEventListener("scroll", restartSettling, { passive: true });
      window.addEventListener("load", restartSettling);
      void nextTick(restartSettling);

      onCleanup(() => {
        if (frame !== null) window.cancelAnimationFrame(frame);
        observer.disconnect();
        window.removeEventListener("resize", restartSettling);
        window.removeEventListener("scroll", restartSettling);
        window.removeEventListener("load", restartSettling);
        setBackgroundArtStart(null);
      });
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

  return { selectedBackgrounds, selectedBackgroundAudio };
}
