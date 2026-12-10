import { useWindowSize } from "@vueuse/core";
import { computed, type ComputedRef, type Ref } from "vue";
import { layout } from "@/v2/tokens";

export type HeroIntrinsicDimensions = Readonly<{
  width: number;
  height: number;
}>;

type HeroStageStyle = Readonly<Record<`--r-hero-stage-${string}`, string>>;

const minimumHeight = Number.parseFloat(layout.heroStageMinHeight);
const firstScreenReservation = Number.parseFloat(
  layout.heroStageFirstScreenReservation,
);
const viewportCap = Number.parseFloat(layout.heroStageViewportCap) / 100;

function hasRenderableDimensions(
  dimensions: HeroIntrinsicDimensions | null,
): dimensions is HeroIntrinsicDimensions {
  return Boolean(
    dimensions &&
    Number.isFinite(dimensions.width) &&
    Number.isFinite(dimensions.height) &&
    dimensions.width > 0 &&
    dimensions.height > 0,
  );
}

/**
 * Keeps the artwork stage dormant until the browser has measured a renderable
 * source. A failed or dimensionless asset must not reserve the detail view.
 * Page CSS may constrain the renderable stage to its content frame, but logo
 * geometry deliberately never participates in this media-only calculation.
 */
export function useHeroStageGeometry(
  intrinsic: Ref<HeroIntrinsicDimensions | null>,
): ComputedRef<HeroStageStyle | undefined> {
  const { width: viewportWidth, height: viewportHeight } = useWindowSize();

  return computed(() => {
    const dimensions = intrinsic.value;
    if (!hasRenderableDimensions(dimensions)) return undefined;

    const width = viewportWidth.value;
    const height = viewportHeight.value;
    if (width <= 0 || height <= 0) return undefined;

    const aspectRatio = dimensions.width / dimensions.height;
    const viewportLimit = height * viewportCap;
    const reservationLimit = Math.max(0, height - firstScreenReservation);
    const maximumHeight = Math.min(viewportLimit, reservationLimit);
    if (maximumHeight <= 0) return undefined;

    const stageHeight = Math.min(
      Math.max(Math.min(width / aspectRatio, maximumHeight), minimumHeight),
      maximumHeight,
    );
    const stageWidth = Math.min(width, stageHeight * aspectRatio);

    return {
      "--r-hero-stage-h": `${stageHeight}px`,
      "--r-hero-stage-w": `${stageWidth}px`,
      "--r-hero-stage-cover-projection": layout.heroStageCoverProjection,
      "--r-hero-stage-backdrop-opacity": layout.heroStageBackdropOpacity,
      "--r-hero-stage-lower-fade-start": layout.heroStageLowerFadeStart,
    };
  });
}
