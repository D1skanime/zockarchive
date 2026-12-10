import { beforeEach, describe, expect, it } from "vitest";
import { ref } from "vue";
import { useHeroStageGeometry } from "./useHeroStageGeometry";

function setViewport(width: number, height: number) {
  Object.defineProperties(window, {
    innerWidth: { configurable: true, value: width },
    innerHeight: { configurable: true, value: height },
  });
  window.dispatchEvent(new Event("resize"));
}

describe("useHeroStageGeometry", () => {
  beforeEach(() => {
    setViewport(0, 0);
  });

  it("does not reserve a stage before both the viewport and source dimensions are usable", () => {
    const intrinsic = ref<{ width: number; height: number } | null>(null);
    const style = useHeroStageGeometry(intrinsic);

    expect(style.value).toBeUndefined();

    setViewport(1920, 1080);
    intrinsic.value = { width: 0, height: 620 };
    expect(style.value).toBeUndefined();
  });

  it("preserves the intrinsic ratio while the viewport cap owns the stage height", () => {
    setViewport(1920, 1080);
    const style = useHeroStageGeometry(ref({ width: 1920, height: 620 }));

    expect(style.value).toMatchObject({
      "--r-hero-stage-h": "486px",
      "--r-hero-stage-w": "1505.032258064516px",
      "--r-hero-stage-cover-projection": "170px",
      "--r-hero-stage-backdrop-opacity": "50%",
      "--r-hero-stage-lower-fade-start": "70%",
    });
  });

  it("uses the first-screen reservation when it is tighter than the viewport cap", () => {
    setViewport(2560, 300);
    const style = useHeroStageGeometry(ref({ width: 1920, height: 620 }));

    expect(style.value).toMatchObject({
      "--r-hero-stage-h": "50px",
      "--r-hero-stage-w": "154.83870967741936px",
    });
  });

  it("reacts to viewport changes without exceeding the configured cap", () => {
    setViewport(1366, 768);
    const style = useHeroStageGeometry(ref({ width: 1920, height: 620 }));

    expect(style.value?.["--r-hero-stage-h"]).toBe("345.6px");
    expect(style.value?.["--r-hero-stage-w"]).toBe("1070.2451612903226px");

    setViewport(3440, 1440);
    expect(style.value?.["--r-hero-stage-h"]).toBe("648px");
    expect(style.value?.["--r-hero-stage-w"]).toBe("2006.7096774193549px");
  });

  it("keeps the approved 3840x1240 Hero narrower than its wide composition frame", () => {
    setViewport(3440, 1308);
    const style = useHeroStageGeometry(ref({ width: 3840, height: 1240 }));

    expect(style.value?.["--r-hero-stage-h"]).toBe("588.6px");
    expect(style.value?.["--r-hero-stage-w"]).toBe("1822.7612903225806px");
    expect(
      Number.parseFloat(style.value?.["--r-hero-stage-w"] ?? "0"),
    ).toBeLessThan(3440);
  });
});
