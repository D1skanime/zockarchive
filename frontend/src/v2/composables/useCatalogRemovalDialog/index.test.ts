import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref } from "vue";
import type { SimpleRom } from "@/v2/data/adapters/legacy/stores/roms";
import { useCatalogRemovalDialog } from ".";

const mocks = vi.hoisted(() => ({
  close: vi.fn(),
  error: vi.fn(),
  galleryRemove: vi.fn(),
  push: vi.fn(),
  remove: vi.fn(),
  removeIds: vi.fn(),
  removeRomsFromCatalog: vi.fn(),
  setContinuePlayingRoms: vi.fn(),
  setRecentRoms: vi.fn(),
  success: vi.fn(),
}));

const romsStore = {
  continuePlayingRoms: [] as SimpleRom[],
  recentRoms: [] as SimpleRom[],
  remove: mocks.remove,
  setContinuePlayingRoms: mocks.setContinuePlayingRoms,
  setRecentRoms: mocks.setRecentRoms,
};

vi.mock("@/plugins/router", () => ({ ROUTES: { PLATFORM: "platform" } }));
vi.mock("vue-router", () => ({
  useRoute: () => ({ name: "rom" }),
  useRouter: () => ({ push: mocks.push }),
}));
vi.mock("@/services/api/catalogRemoval", () => ({
  removeRomsFromCatalog: mocks.removeRomsFromCatalog,
}));
vi.mock("@/v2/composables/useSnackbar", () => ({
  useSnackbar: () => ({ error: mocks.error, success: mocks.success }),
}));
vi.mock("@/v2/data/adapters/legacy/stores/roms", () => ({
  default: () => romsStore,
}));
vi.mock("@/v2/stores/galleryRoms", () => ({
  default: () => ({ remove: mocks.galleryRemove }),
}));
vi.mock("@/v2/stores/gallerySelection", () => ({
  default: () => ({ removeIds: mocks.removeIds }),
}));

function rom(id: number): SimpleRom {
  return { id, name: `Game ${id}` } as SimpleRom;
}

function subject(targets: SimpleRom[], exclude = false) {
  return useCatalogRemovalDialog({
    roms: ref(targets),
    platformId: ref(9),
    excludeOnDelete: ref(exclude),
    closeDialog: mocks.close,
    emit: vi.fn(),
    translate: (key) => key,
  });
}

describe("useCatalogRemovalDialog", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    romsStore.recentRoms = [];
    romsStore.continuePlayingRoms = [];
  });

  it("removes only server-acknowledged entries and redirects after a complete removal", async () => {
    const alpha = rom(1);
    mocks.removeRomsFromCatalog.mockResolvedValue({
      data: {
        successful_items: 1,
        failed_ids: [],
        items: [{ rom_id: alpha.id, exact_exclusion_committed: false }],
      },
    });
    const removal = subject([alpha]);

    await removal.removeCatalogEntries();

    expect(mocks.removeRomsFromCatalog).toHaveBeenCalledWith({
      romIds: [alpha.id],
      excludeFromFutureScans: false,
    });
    expect(mocks.remove).toHaveBeenCalledWith([alpha]);
    expect(mocks.galleryRemove).toHaveBeenCalledWith([alpha]);
    expect(mocks.removeIds).toHaveBeenCalledWith([alpha.id]);
    expect(mocks.close).toHaveBeenCalledOnce();
    expect(mocks.push).toHaveBeenCalledWith({
      name: "platform",
      params: { platform: 9 },
    });
  });

  it("retains an exclusion target for retry until its durable exclusion is acknowledged", async () => {
    const alpha = rom(1);
    const beta = rom(2);
    mocks.removeRomsFromCatalog.mockResolvedValue({
      data: {
        successful_items: 2,
        failed_ids: [],
        items: [
          { rom_id: alpha.id, exact_exclusion_committed: true },
          { rom_id: beta.id, exact_exclusion_committed: false },
        ],
      },
    });
    const targets = ref([alpha, beta]);
    const removal = useCatalogRemovalDialog({
      roms: targets,
      platformId: ref(9),
      excludeOnDelete: ref(true),
      closeDialog: mocks.close,
      emit: vi.fn(),
      translate: (key) => key,
    });

    await removal.removeCatalogEntries();

    expect(mocks.remove).toHaveBeenCalledWith([alpha]);
    expect(targets.value).toEqual([beta]);
    expect(mocks.close).not.toHaveBeenCalled();
    expect(mocks.error).toHaveBeenCalledWith("rom.delete-roms-failed", {
      icon: "mdi-close-circle",
    });
  });

  it("preserves local entries when the request fails", async () => {
    const alpha = rom(1);
    const targets = ref([alpha]);
    const error = vi.spyOn(console, "error").mockImplementation(() => {});
    mocks.removeRomsFromCatalog.mockRejectedValue({
      response: { data: { detail: "Catalog removal unavailable" } },
    });
    const removal = useCatalogRemovalDialog({
      roms: targets,
      platformId: ref(9),
      excludeOnDelete: ref(false),
      closeDialog: mocks.close,
      emit: vi.fn(),
      translate: (key) => key,
    });

    await removal.removeCatalogEntries();

    expect(targets.value).toEqual([alpha]);
    expect(mocks.remove).not.toHaveBeenCalled();
    expect(mocks.close).not.toHaveBeenCalled();
    expect(mocks.error).toHaveBeenCalledWith("Catalog removal unavailable", {
      icon: "mdi-close-circle",
    });
    error.mockRestore();
  });
});
