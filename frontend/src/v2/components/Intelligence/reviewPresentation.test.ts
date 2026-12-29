import { describe, expect, it } from "vitest";
import {
  filenameRegion,
  filenameSuffix,
  reviewTitle,
} from "./reviewPresentation";

describe("review filename presentation", () => {
  it("separates a known region and an unvalidated suffix from the displayed title", () => {
    const name = "Darkwing Duck (Germany)-d1sk.gb";
    expect(filenameRegion(name)).toBe("Germany");
    expect(filenameSuffix(name)).toBe("-d1sk");
    expect(reviewTitle(name, name)).toBe("Darkwing Duck");
  });
  it("keeps an independently named game title and does not invent a region", () => {
    expect(reviewTitle("Disney's Darkwing Duck", "Darkwing Duck.gb")).toBe(
      "Disney's Darkwing Duck",
    );
    expect(filenameRegion("Game (Prototype).gb")).toBeNull();
    expect(filenameSuffix("Game (Germany).gb")).toBeNull();
  });
});
