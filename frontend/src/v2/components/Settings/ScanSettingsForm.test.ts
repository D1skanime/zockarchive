import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import type { Component } from "vue";
import ScanSettingsForm from "./ScanSettingsForm.vue";
import type { ScanForm } from "./scanSettingsForm";

vi.mock("vue-i18n", () => ({
  useI18n: () => ({ t: (key: string) => key }),
}));

const PriorityListStub = {
  name: "PriorityListStub",
  props: ["modelValue", "disabled", "items"],
  emits: ["update:modelValue"],
  template: "<div class='priority-stub' :data-disabled='disabled' />",
};
const ToggleStub = {
  ...PriorityListStub,
  name: "ToggleStub",
  template: "<div class='toggle-stub' :data-disabled='disabled' />",
};
const SelectStub = {
  ...PriorityListStub,
  name: "SelectStub",
  template:
    "<div class='select-stub' :data-disabled='disabled' :data-model='String(modelValue)' />",
};

function form(): ScanForm {
  return {
    metadata: ["igdb"],
    artwork: ["sgdb"],
    coverEnabled: false,
    cover: ["igdb"],
    screenshotEnabled: false,
    screenshot: ["ss"],
    manualEnabled: false,
    manual: ["moby"],
    region: ["us"],
    language: ["en"],
    media: ["box2d"],
    gamelistExport: false,
    gamelistThumbnail: "box2d",
    gamelistImage: "screenshot",
    pegasusExport: false,
  };
}

function mountForm(model = form(), canEdit = true) {
  return mount(ScanSettingsForm, {
    props: { form: model, canEdit },
    global: {
      stubs: {
        ZAIcon: true,
        ZASelect: SelectStub,
        ScanPriorityList: PriorityListStub,
        SettingsSection: { template: "<section><slot /></section>" },
        SettingsSubsection: { template: "<section><slot /></section>" },
        SettingsToggleRow: ToggleStub,
      },
    },
  });
}

function priorityLists(wrapper: ReturnType<typeof mountForm>) {
  return wrapper
    .findAllComponents(PriorityListStub as Component)
    .filter((child) => child.exists());
}

function toggles(wrapper: ReturnType<typeof mountForm>) {
  return wrapper
    .findAllComponents(ToggleStub as Component)
    .filter((child) => child.exists());
}

function selects(wrapper: ReturnType<typeof mountForm>) {
  return wrapper
    .findAllComponents(SelectStub as Component)
    .filter((child) => child.exists());
}

describe("ScanSettingsForm", () => {
  it("forwards editing permission to every editable child", () => {
    const wrapper = mountForm(form(), false);

    expect(
      wrapper
        .findAll(".priority-stub, .toggle-stub, .select-stub")
        .every((child) => child.attributes("data-disabled") === "true"),
    ).toBe(true);
  });

  it("writes priority, toggle, and select model updates into the supplied form", async () => {
    const model = form();
    const wrapper = mountForm(model);
    const priorities = priorityLists(wrapper);
    const toggleRows = toggles(wrapper);
    const selectRows = selects(wrapper);

    // Child components are ordered by template position. Emit their public
    // v-model contracts directly, rather than exercising pointer behavior.
    priorities[0].vm.$emit("update:modelValue", ["moby", "igdb"]);
    toggleRows[0].vm.$emit("update:modelValue", true);
    selectRows[0].vm.$emit("update:modelValue", ["box2d", "manual"]);
    toggleRows[3].vm.$emit("update:modelValue", true);
    selectRows[1].vm.$emit("update:modelValue", "miximage");
    selectRows[2].vm.$emit("update:modelValue", "title_screen");
    toggleRows[4].vm.$emit("update:modelValue", true);
    await wrapper.vm.$nextTick();

    expect(model.metadata).toEqual(["moby", "igdb"]);
    expect(model.coverEnabled).toBe(true);
    expect(model.media).toEqual(["box2d", "manual"]);
    expect(model.gamelistExport).toBe(true);
    expect(model.gamelistThumbnail).toBe("miximage");
    expect(model.gamelistImage).toBe("title_screen");
    expect(model.pegasusExport).toBe(true);
  });

  it("uses the current form values for media and export selects", () => {
    const model = form();
    model.gamelistExport = true;
    model.gamelistThumbnail = "physical";
    const wrapper = mountForm(model);
    const children = wrapper.findAll(".select-stub");

    expect(children[0].attributes("data-model")).toBe("box2d");
    expect(children[1].attributes("data-model")).toBe("physical");
    expect(children[2].attributes("data-model")).toBe("screenshot");
    expect(children[1].attributes("data-disabled")).toBe("false");
  });
});
