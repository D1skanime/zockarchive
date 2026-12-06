import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Config } from "@/v2/data/adapters/legacy/stores/config";
import ScanSettings from "./ScanSettings.vue";

const mocks = vi.hoisted(() => ({
  fetchConfig: vi.fn(),
  updateScanSettings: vi.fn(),
  confirm: vi.fn(),
  snackbar: { error: vi.fn(), success: vi.fn() },
  routeLeave: undefined as undefined | (() => Promise<boolean>),
  config: { value: {} as Record<string, unknown> },
  scopes: ["platforms.write"] as string[],
}));

vi.mock("vue-i18n", () => ({
  useI18n: () => ({
    t: (key: string, values?: { detail?: string }) =>
      values?.detail ? `${key}: ${values.detail}` : key,
  }),
}));

vi.mock("vue-router", () => ({
  onBeforeRouteLeave: (guard: () => Promise<boolean>) => {
    mocks.routeLeave = guard;
  },
}));

vi.mock("pinia", () => ({
  storeToRefs: () => ({ config: mocks.config }),
}));

vi.mock("@/v2/composables/useConfirm", () => ({
  useConfirm: () => mocks.confirm,
}));

vi.mock("@/v2/composables/useSnackbar", () => ({
  useSnackbar: () => mocks.snackbar,
}));

vi.mock("@/v2/data/adapters/legacy/services/api/config", () => ({
  default: { updateScanSettings: mocks.updateScanSettings },
}));

vi.mock("@/v2/data/adapters/legacy/stores/auth", () => ({
  default: () => ({ scopes: mocks.scopes }),
}));

vi.mock("@/v2/data/adapters/legacy/stores/config", () => ({
  default: () => ({
    config: mocks.config.value,
    fetchConfig: mocks.fetchConfig,
  }),
}));

function config(overrides: Record<string, unknown> = {}): Config {
  return {
    CONFIG_FILE_MOUNTED: true,
    CONFIG_FILE_WRITABLE: true,
    CONFIG_FILE_PARSE_ERROR: null,
    SCAN_METADATA_PRIORITY: ["igdb"],
    SCAN_ARTWORK_PRIORITY: ["sgdb"],
    SCAN_ARTWORK_PRIORITY_OVERRIDES: { url_cover: ["moby"] },
    SCAN_REGION_PRIORITY: ["us"],
    SCAN_LANGUAGE_PRIORITY: ["en"],
    SCAN_MEDIA: ["box2d"],
    GAMELIST_AUTO_EXPORT_ON_SCAN: false,
    GAMELIST_MEDIA_THUMBNAIL: "box2d",
    GAMELIST_MEDIA_IMAGE: "screenshot",
    PEGASUS_AUTO_EXPORT_ON_SCAN: false,
    ...overrides,
  } as unknown as Config;
}

function mountSettings() {
  return mount(ScanSettings, {
    global: {
      stubs: {
        ZAAlert: { template: "<div><slot /><slot name='actions' /></div>" },
        ZABtn: true,
        ZASpinner: true,
        ScanSettingsForm: { props: ["form", "canEdit"], template: "<div />" },
      },
    },
  });
}

type SettingsVm = {
  form: { metadata: string[]; coverEnabled: boolean; cover: string[] };
  dirty: boolean;
  loading: boolean;
  loadError: boolean;
  saving: boolean;
  loadConfig: () => Promise<void>;
  onReset: () => void;
  onSave: () => Promise<void>;
  onBeforeUnload: (event: BeforeUnloadEvent) => void;
};

function vm(wrapper: ReturnType<typeof mountSettings>) {
  return wrapper.vm as unknown as SettingsVm;
}

describe("ScanSettings", () => {
  beforeEach(() => {
    mocks.fetchConfig.mockReset();
    mocks.updateScanSettings.mockReset();
    mocks.confirm.mockReset();
    mocks.snackbar.error.mockReset();
    mocks.snackbar.success.mockReset();
    mocks.routeLeave = undefined;
    mocks.scopes.splice(0, mocks.scopes.length, "platforms.write");
    mocks.config.value = config();
    mocks.fetchConfig.mockResolvedValue(mocks.config.value);
  });

  it("loads a fresh config into a clean editable form", async () => {
    const wrapper = mountSettings();
    await flushPromises();

    expect(mocks.fetchConfig).toHaveBeenCalledWith({ rethrow: true });
    expect(vm(wrapper).form.metadata).toEqual(["igdb"]);
    expect(vm(wrapper).form.coverEnabled).toBe(true);
    expect(vm(wrapper).dirty).toBe(false);
    expect(vm(wrapper).loading).toBe(false);
  });

  it("reports a failed initial load and leaves loading", async () => {
    mocks.fetchConfig.mockRejectedValueOnce(new Error("offline"));
    const wrapper = mountSettings();
    await flushPromises();

    expect(vm(wrapper).loadError).toBe(true);
    expect(vm(wrapper).loading).toBe(false);
  });

  it("resets pending edits from the current config snapshot", async () => {
    const wrapper = mountSettings();
    await flushPromises();
    vm(wrapper).form.metadata = ["moby"];
    expect(vm(wrapper).dirty).toBe(true);

    vm(wrapper).onReset();

    expect(vm(wrapper).form.metadata).toEqual(["igdb"]);
    expect(vm(wrapper).dirty).toBe(false);
  });

  it("saves the normalized scan payload, refreshes config, and clears dirty state", async () => {
    const wrapper = mountSettings();
    await flushPromises();
    vm(wrapper).form.metadata = ["moby"];
    vm(wrapper).form.coverEnabled = false;

    await vm(wrapper).onSave();

    expect(mocks.updateScanSettings).toHaveBeenCalledWith({
      metadata_priority: ["moby"],
      artwork_priority: ["sgdb"],
      cover_priority: null,
      screenshot_priority: null,
      manual_priority: null,
      region_priority: ["us"],
      language_priority: ["en"],
      media: ["box2d"],
      gamelist_export: false,
      gamelist_thumbnail: "box2d",
      gamelist_image: "screenshot",
      pegasus_export: false,
    });
    expect(mocks.fetchConfig).toHaveBeenLastCalledWith();
    expect(mocks.snackbar.success).toHaveBeenCalledWith(
      "settings.scan-settings-saved",
    );
    expect(vm(wrapper).dirty).toBe(false);
    expect(vm(wrapper).saving).toBe(false);
  });

  it("keeps edits and exposes backend details when saving fails", async () => {
    mocks.updateScanSettings.mockRejectedValueOnce({
      response: { data: { detail: "read-only config" } },
    });
    const wrapper = mountSettings();
    await flushPromises();
    vm(wrapper).form.metadata = ["moby"];

    await vm(wrapper).onSave();

    expect(mocks.snackbar.error).toHaveBeenCalledWith(
      "settings.scan-settings-save-error: read-only config",
    );
    expect(vm(wrapper).dirty).toBe(true);
    expect(vm(wrapper).saving).toBe(false);
  });

  it("guards route changes and unload only for editable pending changes", async () => {
    const wrapper = mountSettings();
    await flushPromises();
    vm(wrapper).form.metadata = ["moby"];
    mocks.confirm.mockResolvedValueOnce(false);
    const unload = new Event("beforeunload", { cancelable: true });

    await expect(mocks.routeLeave?.()).resolves.toBe(false);
    vm(wrapper).onBeforeUnload(unload as BeforeUnloadEvent);

    expect(mocks.confirm).toHaveBeenCalledWith({
      title: "settings.scan-leave-title",
      body: "settings.scan-leave-body",
      confirmText: "settings.scan-leave-confirm",
      tone: "warning",
    });
    expect(unload.defaultPrevented).toBe(true);

    mocks.scopes.splice(0, mocks.scopes.length);
    const readOnlyWrapper = mountSettings();
    await flushPromises();
    vm(readOnlyWrapper).form.metadata = ["moby"];
    expect(await mocks.routeLeave?.()).toBe(true);
  });

  it("removes the unload guard when the view is unmounted", async () => {
    const removeListener = vi.spyOn(window, "removeEventListener");
    const wrapper = mountSettings();
    await flushPromises();

    wrapper.unmount();

    expect(removeListener).toHaveBeenCalledWith(
      "beforeunload",
      expect.any(Function),
    );
    removeListener.mockRestore();
  });
});
