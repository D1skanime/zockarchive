import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import DownloadModeSelector from "./DownloadModeSelector.vue";

vi.mock("vue-i18n", () => ({
  useI18n: () => ({
    t: (key: string) =>
      ({
        "rom.download-browser-mode": "Standard browser download",
        "rom.download-standard-description": "Browser handles each file",
      })[key] ?? key,
  }),
}));

describe("DownloadModeSelector", () => {
  it("describes the released native browser mode without a mode control", () => {
    const wrapper = mount(DownloadModeSelector);

    expect(wrapper.text()).toContain("Standard browser download");
    expect(wrapper.text()).toContain("Browser handles each file");
    expect(wrapper.findAll("input")).toHaveLength(0);
    expect(wrapper.emitted("update:modelValue")).toBeUndefined();
  });
});
