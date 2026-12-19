import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { nextTick } from "vue";
import type { PcComponentSchema } from "@/__generated__";
import DownloadSelectionDialog, {
  type PreparedDownloadSelection,
} from "./DownloadSelectionDialog.vue";

vi.mock("vue-i18n", () => ({
  useI18n: () => ({ t: (key: string) => key }),
}));

const preparedSelection: PreparedDownloadSelection = {
  member_count: 3,
  total_size_bytes: 600,
  structure_bound_main_game: false,
  groups: [
    {
      category: "main_game",
      member_count: 1,
      total_size_bytes: 100,
      selected_member_count: 1,
      selected_size_bytes: 100,
      members: [
        {
          id: 1,
          name: "setup.exe",
          size_bytes: 100,
          category: "main_game",
          classification: "installer",
          preparation_state: "ready",
          browser_readiness: "ready",
          default_selected: true,
        },
      ],
    },
    {
      category: "dlcs",
      member_count: 2,
      total_size_bytes: 500,
      selected_member_count: 0,
      selected_size_bytes: 0,
      members: [
        {
          id: 2,
          name: "dlc.bin",
          size_bytes: 200,
          category: "dlcs",
          classification: "file",
          preparation_state: "ready",
          browser_readiness: "ready",
          default_selected: false,
        },
        {
          id: 3,
          name: "new-dlc.bin",
          size_bytes: 300,
          category: "dlcs",
          classification: "file",
          preparation_state: "preparing",
          browser_readiness: "pending",
          default_selected: false,
        },
      ],
    },
  ],
};

const components = [
  {
    id: 10,
    manifest_members: [{ id: 1 }, { id: 2 }, { id: 3 }],
  },
] as PcComponentSchema[];

type DialogSetup = {
  setGroupSelected: (category: "main_game" | "dlcs", selected: boolean) => void;
  setPreparedMemberSelected: (id: number, selected: boolean) => void;
  start: () => void;
};

async function dialogSetup() {
  const wrapper = mount(DownloadSelectionDialog, {
    props: {
      modelValue: false,
      components,
      preparedSelection,
    },
    global: {
      stubs: {
        ZADialog: { template: '<div><slot name="footer" /></div>' },
        ZACheckbox: true,
        ZACollapsible: true,
        ZABtn: true,
        DownloadSelectionFooter: true,
      },
    },
  });
  await wrapper.setProps({ modelValue: true });
  await nextTick();
  return {
    wrapper,
    setup: (wrapper.vm.$ as unknown as { setupState: DialogSetup }).setupState,
  };
}

describe("prepared download selection handlers", () => {
  it("adds only ready group members and sends their bounded start payload", async () => {
    const { wrapper, setup } = await dialogSetup();

    setup.setGroupSelected("dlcs", true);
    setup.start();

    expect(wrapper.emitted("start")).toEqual([
      [
        {
          archiveSetId: undefined,
          selectedMemberIds: [1, 2],
          componentIds: [10],
          wholeFolder: undefined,
        },
      ],
    ]);
    expect(wrapper.emitted("update:modelValue")).toEqual([[false]]);
  });

  it("keeps individual deselection independent from group selection", async () => {
    const { wrapper, setup } = await dialogSetup();

    setup.setGroupSelected("dlcs", true);
    setup.setPreparedMemberSelected(2, false);
    setup.start();

    expect(wrapper.emitted("start")?.[0]).toEqual([
      expect.objectContaining({ selectedMemberIds: [1] }),
    ]);
  });

  it("does not start a preparation-only selection", async () => {
    const { wrapper, setup } = await dialogSetup();

    setup.setGroupSelected("main_game", false);
    setup.setPreparedMemberSelected(3, true);
    setup.start();

    expect(wrapper.emitted("start")).toBeUndefined();
    expect(wrapper.emitted("update:modelValue")).toBeUndefined();
  });
});
