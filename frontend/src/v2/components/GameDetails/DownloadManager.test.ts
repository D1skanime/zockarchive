import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import DownloadOverview from "@/v2/components/Downloads/DownloadOverview.vue";
import DownloadManager from "./DownloadManager.vue";

vi.mock("@/v2/composables/useBrowserDownloadQueue/localJournal", () => ({
  getCommittedPart: vi.fn().mockResolvedValue(null),
  getOrderRoot: vi.fn().mockResolvedValue(null),
  recordCommittedPart: vi.fn().mockResolvedValue(undefined),
  removeCommittedPart: vi.fn().mockResolvedValue(undefined),
  saveOrderRoot: vi.fn().mockResolvedValue(undefined),
}));

vi.mock("vue-i18n", () => ({
  useI18n: () => ({ t: (key: string) => key }),
}));

describe("DownloadManager", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("delegates the selected ROM to the current download overview", () => {
    const wrapper = mount(DownloadManager, {
      global: { plugins: [createPinia()] },
      props: { romId: 7 },
    });

    expect(wrapper.findComponent(DownloadOverview).props("romId")).toBe(7);
  });
});
