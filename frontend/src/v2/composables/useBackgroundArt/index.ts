// useBackgroundArt
//
// Tiny pass-through for the AppLayout's backdrop setter. Views + cards call
// `setBackgroundArt(url)` on hover / mount so the nearest layout cross-fades
// to that image. Uses provide/inject rather than a Pinia store because the
// setter is purely presentational and doesn't need persistence.
import { inject } from "vue";

export type SetBackgroundArt = (url: string | null) => void;
export type SetBackgroundArtFallbackSuppressed = (suppressed: boolean) => void;
export type SetBackgroundArtStart = (start: number | null) => void;

export const BACKGROUND_ART_KEY = "r-v2-set-background-art" as const;
export const BACKGROUND_ART_FALLBACK_SUPPRESSION_KEY =
  "r-v2-set-background-art-fallback-suppressed" as const;
export const BACKGROUND_ART_START_KEY =
  "r-v2-set-background-art-start" as const;

export function useBackgroundArt(): SetBackgroundArt {
  // Fall back to a no-op when used outside AppLayout (e.g. in Storybook)
  // so components can call it unconditionally.
  return inject<SetBackgroundArt>(BACKGROUND_ART_KEY, () => undefined);
}

// Game Details suppresses the Glass fallback only while a renderable Hero
// dissolves into an owned background. Other routes retain the default policy.
export function useBackgroundArtFallbackSuppression(): SetBackgroundArtFallbackSuppressed {
  return inject<SetBackgroundArtFallbackSuppressed>(
    BACKGROUND_ART_FALLBACK_SUPPRESSION_KEY,
    () => undefined,
  );
}

// A route can bound the shared fixed renderer without taking ownership of its
// image layers. Game Details uses this to keep selected page art below Hero.
export function useBackgroundArtStart(): SetBackgroundArtStart {
  return inject<SetBackgroundArtStart>(
    BACKGROUND_ART_START_KEY,
    () => undefined,
  );
}
