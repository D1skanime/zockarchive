import { shallowMount, flushPromises } from "@vue/test-utils";
import mitt from "mitt";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ref } from "vue";
import type { SimpleRom } from "@/stores/roms";
import type { Events } from "@/types/emitter";
import MatchRomDialog from "@/v2/components/Dialogs/MatchRomDialog.vue";
import {
  getMatchedProviders,
  isPcMatchTarget,
  isUnchangedClassicMatchPayload,
  type PcMatchTarget,
} from "@/v2/components/MatchRom/types";
import { resolveDescription } from "@/v2/composables/useManualDescription";

describe("MatchRomDialog PC targets", () => {
  it("requires a concrete classified component identity", () => {
    const target = {
      kind: "component",
      romId: 41,
      componentId: 7,
      componentKind: "dlc",
      label: "The Royal Edition",
    } satisfies PcMatchTarget;

    expect(target.componentKind).toBe("dlc");
    expect(isPcMatchTarget(target)).toBe(true);
  });
});

function matchDialogSource(): string {
  return readFileSync(
    resolve(process.cwd(), "src/v2/components/Dialogs/MatchRomDialog.vue"),
    "utf8",
  );
}

describe("MatchRomDialog operation parity guards", () => {
  it("uses the typed PC cover helper without changing classic search mapping", () => {
    const source = matchDialogSource();

    expect(source).toContain("getPcCandidateCover(candidate)");
    expect(source).not.toContain("candidate.media[0]?.url");
  });

  it("keeps the classic match context until the update succeeds", () => {
    const source = matchDialogSource();

    expect(source).toContain("const data = await submitClassicMatch({");
    expect(source).toContain("targetRom,");
    expect(source).toContain("matchedRom: payload.matchedRom,");
    expect(source).toContain("closeDialog();\n  } catch");
    expect(source).not.toContain(
      "} finally {\n    matching.value = false;\n    closeDialog();",
    );
  });

  it("keeps specialized PC parent and DLC endpoints behind their target guard", () => {
    const source = matchDialogSource();

    expect(source).toContain('pcTarget.value.kind === "component"');
    expect(source).toContain("romApi.selectPcComponentMetadataCandidate");
    expect(source).toContain("romApi.selectPcMetadataCandidate");
    expect(source).toContain("expected_version: expectedVersion");
    expect(source).toContain("selected_media_ids: selectedMedia");
  });

  it("closes PC matches before best-effort refresh and isolates refresh errors", () => {
    const source = matchDialogSource();
    const pcAssignment = source.slice(
      source.indexOf("if (pcTarget.value)"),
      source.indexOf("const targetRom"),
    );
    const closeIndex = pcAssignment.indexOf("closeDialog();");
    const refreshIndex = pcAssignment.indexOf("await refresh");

    expect(closeIndex).toBeGreaterThan(-1);
    expect(refreshIndex).toBeGreaterThan(closeIndex);
    expect(pcAssignment).toContain("try {");
    expect(pcAssignment).toContain("catch (refreshError: unknown)");
    expect(pcAssignment).toContain(
      "closeDialog();\n    try {\n      await refresh?.();",
    );
  });
});

const dialogMocks = vi.hoisted(() => ({
  locale: { value: "de" },
  searchRom: vi.fn(),
  searchPcMetadataCandidates: vi.fn(),
  searchPcComponentMetadataCandidates: vi.fn(),
  selectPcMetadataCandidate: vi.fn(),
  selectPcComponentMetadataCandidate: vi.fn(),
  updateRom: vi.fn(),
  update: vi.fn(),
  refreshOwnedMedia: vi.fn(),
  recoverProviderMediaConflict: vi.fn(),
  success: vi.fn(),
  error: vi.fn(),
}));
vi.mock("vue-i18n", () => ({
  useI18n: () => ({
    locale: dialogMocks.locale,
    t: (key: string) => key,
  }),
}));
vi.mock("vue-router", () => ({ useRoute: () => ({ name: "rom" }) }));
vi.mock("@/v2/composables/useBreakpoint", () => ({
  useBreakpoint: () => ({ lgAndUp: true }),
}));
vi.mock("@/v2/composables/useSnackbar", () => ({
  useSnackbar: () => ({
    success: dialogMocks.success,
    error: dialogMocks.error,
  }),
}));
vi.mock("@/v2/data/adapters/legacy/services/api/rom", () => ({
  default: dialogMocks,
}));
vi.mock("@/v2/data/adapters/legacy/stores/roms", () => ({
  default: () => ({
    update: dialogMocks.update,
  }),
}));
vi.mock("@/v2/composables/useOwnedMediaRefresh", () => ({
  useOwnedMediaRefresh: () => ({
    refreshOwnedMedia: dialogMocks.refreshOwnedMedia,
    recoverProviderMediaConflict: dialogMocks.recoverProviderMediaConflict,
  }),
}));
vi.mock("@/v2/data/adapters/legacy/stores/heartbeat", () => ({
  default: () =>
    ref({
      METADATA_SOURCES: { SS_API_ENABLED: true, STEAM_API_ENABLED: true },
    }),
}));
vi.mock("@v2/lib", async () => {
  const { defineComponent } = await import("vue");
  return Object.fromEntries(
    [
      "ZABtn",
      "ZAAlert",
      "ZADialog",
      "ZAIcon",
      "ZASelect",
      "ZASliderBtnGroup",
      "ZASpinner",
      "ZATextField",
    ].map((key) => [
      key,
      defineComponent({ name: key, template: "<div><slot /></div>" }),
    ]),
  );
});
vi.mock("@/v2/components/MatchRom/MatchRomBodyGrid.vue", () => ({
  default: {
    name: "MatchRomBodyGrid",
    props: ["results", "searching"],
    template: "<div />",
  },
}));
vi.mock("@/v2/components/MatchRom/MatchRomBodyList.vue", () => ({
  default: {
    name: "MatchRomBodyList",
    props: ["results"],
    template: "<div />",
  },
}));
vi.mock("@/v2/components/MatchRom/MatchRomToolbar.vue", () => ({
  default: {
    name: "MatchRomToolbar",
    emits: ["search", "update:searchText"],
    template: "<div />",
  },
}));
vi.mock("@/v2/components/MatchRom/MatchRomProviderFilter.vue", () => ({
  default: { template: "<div />" },
}));

const version = "2026-10-22T08:00:00+00:00";
const matched = {
  id: 9,
  platform_id: 1,
  name: "Game",
  ss_id: 33,
  summary: "Untrusted fallback",
  ss_metadata: {
    text_variants: { de: { source_language: "de", summary: "Deutsch" } },
  },
};
const targetFields: Partial<SimpleRom> = {
  id: 41,
  name: "Game",
  fs_name_no_tags: "Game",
  updated_at: version,
  ss_id: 33,
  manual_metadata: { descriptions: { en: "Saved English" } },
};
const target = targetFields as SimpleRom;
const sameIdTarget = {
  ...target,
  igdb_id: 9,
  steam_id: null,
  sgdb_id: null,
  ss_id: null,
  moby_id: null,
  flashpoint_id: null,
  launchbox_id: null,
  libretro_id: null,
  ra_id: null,
  hasheous_id: null,
  tgdb_id: null,
  hltb_id: null,
  name: "Game",
  name_sort_key: null,
  slug: null,
  summary: null,
  url_cover: null,
  manual_metadata: null,
} as SimpleRom;
const sameIgdbMatch = {
  ...matched,
  igdb_id: 9,
  ss_id: undefined,
};
const pcCandidate = {
  id: "steam:33",
  provider: "steam",
  title: "Game",
  media: [],
  steam_metadata: {
    text_variants: { de: { source_language: "german", summary: "Deutsch" } },
  },
};

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: Error) => void;
  const promise = new Promise<T>((yes, no) => {
    resolve = yes;
    reject = no;
  });
  return { promise, resolve, reject };
}

function mountDialog() {
  const emitter = mitt<Events>();
  const wrapper = shallowMount(MatchRomDialog, {
    global: {
      provide: { emitter },
      stubs: {
        ZADialog: {
          name: "ZADialog",
          props: ["modelValue", "persistent"],
          template:
            "<div><slot name='toolbar' /><slot name='content' /><slot name='footer' /></div>",
        },
      },
    },
  });
  const search = async () => {
    wrapper.findComponent({ name: "MatchRomToolbar" }).vm.$emit("search");
    await flushPromises();
  };
  const body = () => wrapper.findComponent({ name: "MatchRomBodyGrid" });
  const confirm = async () => {
    body().vm.$emit("confirm", {
      matchedRom: body().props("results")[0],
      cover: undefined,
      confirmedProviders: getMatchedProviders(body().props("results")[0]).map(
        ({ key }) => key,
      ),
    });
    await flushPromises();
  };
  return { wrapper, emitter, search, body, confirm };
}

describe("matching captured language event flow", () => {
  const mounted: ReturnType<typeof mountDialog>[] = [];
  beforeEach(() => {
    vi.clearAllMocks();
    dialogMocks.locale.value = "de";
    dialogMocks.searchRom.mockResolvedValue({ data: [matched], headers: {} });
    dialogMocks.searchPcMetadataCandidates.mockResolvedValue({
      expectedVersion: version,
      candidates: [pcCandidate],
    });
    dialogMocks.searchPcComponentMetadataCandidates.mockResolvedValue({
      expectedVersion: version,
      candidates: [pcCandidate],
    });
    dialogMocks.selectPcMetadataCandidate.mockResolvedValue({});
    dialogMocks.selectPcComponentMetadataCandidate.mockResolvedValue({});
    dialogMocks.updateRom.mockResolvedValue({ data: target });
    dialogMocks.refreshOwnedMedia.mockResolvedValue({
      status: "success",
      rom: sameIdTarget,
    });
    dialogMocks.recoverProviderMediaConflict.mockResolvedValue({
      status: "not-provider-media-conflict",
    });
  });
  afterEach(() => {
    mounted.splice(0).forEach(({ wrapper }) => wrapper.unmount());
  });
  function setup() {
    const result = mountDialog();
    mounted.push(result);
    return result;
  }

  it("treats only an exact classic payload as a same-ID media refresh", () => {
    expect(isUnchangedClassicMatchPayload(sameIdTarget, sameIdTarget)).toBe(
      true,
    );

    for (const field of [
      "igdb_id",
      "steam_id",
      "sgdb_id",
      "ss_id",
      "moby_id",
      "flashpoint_id",
      "launchbox_id",
      "libretro_id",
      "ra_id",
      "hasheous_id",
      "tgdb_id",
      "hltb_id",
      "name",
      "name_sort_key",
      "slug",
      "summary",
      "url_cover",
      "manual_metadata",
    ] as const) {
      expect(
        isUnchangedClassicMatchPayload(sameIdTarget, {
          ...sameIdTarget,
          [field]: field === "manual_metadata" ? {} : "changed",
        }),
      ).toBe(false);
    }
  });

  it("refreshes an exact same-IGDB confirmation without issuing an update", async () => {
    const ui = setup();
    dialogMocks.searchRom.mockResolvedValueOnce({
      data: [sameIgdbMatch],
      headers: {},
    });
    ui.emitter.emit("showMatchRomDialog", sameIdTarget);
    await ui.search();
    await ui.confirm();

    expect(dialogMocks.refreshOwnedMedia).toHaveBeenCalledWith(41, version);
    expect(dialogMocks.updateRom).not.toHaveBeenCalled();
    expect(dialogMocks.update).toHaveBeenCalledWith(sameIdTarget);
  });

  it("updates changed same-IGDB metadata and recovers a retryable 409", async () => {
    const recovered = {
      ...sameIdTarget,
      updated_at: "2026-10-23T08:00:00+00:00",
    };
    const conflict = {
      response: {
        status: 409,
        data: { detail: "Provider media download failed" },
      },
    };
    dialogMocks.updateRom.mockRejectedValueOnce(conflict);
    dialogMocks.recoverProviderMediaConflict.mockResolvedValueOnce({
      status: "recovered",
      rom: recovered,
    });
    const ui = setup();
    dialogMocks.searchRom.mockResolvedValueOnce({
      data: [sameIgdbMatch],
      headers: {},
    });
    ui.emitter.emit("showMatchRomDialog", {
      ...sameIdTarget,
      manual_metadata: { descriptions: { en: "Keep this" } },
    });
    await ui.search();
    await ui.confirm();

    expect(dialogMocks.updateRom).toHaveBeenCalledWith(
      expect.objectContaining({
        metadataLocale: "de",
        expectedVersion: version,
      }),
    );
    expect(dialogMocks.refreshOwnedMedia).not.toHaveBeenCalled();
    expect(dialogMocks.recoverProviderMediaConflict).toHaveBeenCalledWith(
      41,
      conflict,
    );
    expect(dialogMocks.error).toHaveBeenCalledOnce();
    expect(ui.body().props("results")).toHaveLength(1);
    expect(
      ui.wrapper.findComponent({ name: "ZADialog" }).props("modelValue"),
    ).toBe(true);
    expect(
      ui.wrapper.findComponent({ name: "ZADialog" }).props("persistent"),
    ).toBe(false);
  });

  it.each(["de", "fr", "en"])(
    "captures %s search and confirmation without copying display text into a draft",
    async (locale) => {
      const ui = setup();
      dialogMocks.locale.value = locale;
      ui.emitter.emit("showMatchRomDialog", target);
      await ui.search();
      expect(dialogMocks.searchRom).toHaveBeenCalledWith(
        expect.objectContaining({ metadataLocale: locale }),
      );
      dialogMocks.locale.value = "fr-CH";
      await ui.confirm();
      expect(dialogMocks.updateRom).toHaveBeenCalledWith(
        expect.objectContaining({
          metadataLocale: locale,
          expectedVersion: version,
        }),
      );
      const submitted = dialogMocks.updateRom.mock.calls[0][0].rom;
      expect(submitted.manual_metadata).toBeNull();
      expect(submitted.summary).not.toBe("Untrusted fallback");
      expect(dialogMocks.update).toHaveBeenCalledWith(target);
      expect(target.manual_metadata?.descriptions?.en).toBe("Saved English");
    },
  );

  it.each(["rom", "component"] as const)(
    "captures PC %s search and selection language and version",
    async (kind) => {
      const ui = setup();
      const refresh = vi.fn();
      ui.emitter.emit("showPcMatchRomDialog", {
        target:
          kind === "rom"
            ? { kind, romId: 41, label: "Game" }
            : {
                kind,
                romId: 41,
                componentId: 7,
                componentKind: "dlc",
                label: "Game",
              },
        refresh,
      });
      await ui.search();
      const search =
        kind === "rom"
          ? dialogMocks.searchPcMetadataCandidates
          : dialogMocks.searchPcComponentMetadataCandidates;
      expect(search).toHaveBeenCalledWith(
        expect.objectContaining({ metadataLocale: "de" }),
      );
      dialogMocks.locale.value = "fr";
      await ui.confirm();
      const select =
        kind === "rom"
          ? dialogMocks.selectPcMetadataCandidate
          : dialogMocks.selectPcComponentMetadataCandidate;
      expect(select).toHaveBeenCalledWith(
        expect.objectContaining({
          selection: expect.objectContaining({
            candidate_id: "steam:33",
            metadata_locale: "de",
            expected_version: version,
          }),
        }),
      );
      expect(refresh).toHaveBeenCalledOnce();
    },
  );

  it("invalidates a pending search when another entity opens", async () => {
    const pending = deferred<{ data: (typeof matched)[] }>();
    dialogMocks.searchRom.mockReturnValueOnce(pending.promise);
    const ui = setup();
    ui.emitter.emit("showMatchRomDialog", target);
    await ui.search();
    ui.emitter.emit("showMatchRomDialog", { ...target, id: 42 });
    pending.resolve({ data: [matched] });
    await flushPromises();
    expect(ui.body().props("results")).toEqual([]);
    expect(ui.body().props("searching")).toBe(false);
  });

  it("keeps newer candidates when an older request resolves last", async () => {
    const pending = deferred<{ data: (typeof matched)[] }>();
    dialogMocks.searchRom.mockReturnValueOnce(pending.promise);
    const ui = setup();
    ui.emitter.emit("showMatchRomDialog", target);
    await ui.search();
    ui.emitter.emit("showMatchRomDialog", { ...target, id: 42 });
    dialogMocks.locale.value = "fr";
    await ui.search();
    pending.resolve({ data: [{ ...matched, name: "Old result" }] });
    await flushPromises();
    expect(ui.body().props("results")[0].name).toBe("Game");
    await ui.confirm();
    expect(dialogMocks.updateRom).toHaveBeenCalledWith(
      expect.objectContaining({
        metadataLocale: "fr",
        rom: expect.objectContaining({ id: 42 }),
      }),
    );
  });

  it("keeps failed confirmation open for retry without false success", async () => {
    dialogMocks.updateRom.mockRejectedValueOnce(new Error("conflict"));
    const ui = setup();
    ui.emitter.emit("showMatchRomDialog", target);
    await ui.search();
    await ui.confirm();
    expect(dialogMocks.success).not.toHaveBeenCalled();
    expect(dialogMocks.error).toHaveBeenCalledOnce();
    expect(ui.body().props("results")).toHaveLength(1);
    await ui.confirm();
    expect(dialogMocks.success).toHaveBeenCalledOnce();
  });
  it("captures a fresh preference only for the next explicit search", async () => {
    const ui = setup();
    ui.emitter.emit("showMatchRomDialog", target);
    await ui.search();
    dialogMocks.locale.value = "fr";
    expect(dialogMocks.searchRom).toHaveBeenCalledTimes(1);
    await ui.search();
    expect(dialogMocks.searchRom).toHaveBeenLastCalledWith(
      expect.objectContaining({ metadataLocale: "fr" }),
    );
    await ui.confirm();
    expect(dialogMocks.updateRom).toHaveBeenCalledWith(
      expect.objectContaining({ metadataLocale: "fr" }),
    );
  });

  it("retains PC candidate query, language and selection after a failed confirmation", async () => {
    const ui = setup();
    const refresh = vi.fn();
    ui.emitter.emit("showPcMatchRomDialog", {
      target: { kind: "rom", romId: 41, label: "Game" },
      refresh,
    });
    await ui.search();
    ui.wrapper
      .findComponent({ name: "MatchRomToolbar" })
      .vm.$emit("update:searchText", "Changed input");
    dialogMocks.locale.value = "fr";
    dialogMocks.selectPcMetadataCandidate.mockRejectedValueOnce(
      new Error("conflict"),
    );
    await ui.confirm();
    expect(dialogMocks.success).not.toHaveBeenCalled();
    expect(refresh).not.toHaveBeenCalled();
    expect(ui.body().props("results")).toHaveLength(1);
    await ui.confirm();
    expect(dialogMocks.selectPcMetadataCandidate).toHaveBeenLastCalledWith(
      expect.objectContaining({
        selection: expect.objectContaining({
          query: "Game",
          metadata_locale: "de",
          expected_version: version,
        }),
      }),
    );
    expect(refresh).toHaveBeenCalledOnce();
  });

  it.each(["de", "fr"])(
    "renders reloaded %s provider provenance ahead of protected manual English",
    async (locale) => {
      const manual = { descriptions: { en: "Saved English" } };
      const provider = {
        text_variants: {
          [locale]: { source_language: locale, summary: "Localized provider" },
        },
      };
      const reloaded = {
        ...target,
        manual_metadata: manual,
        ss_metadata: provider,
      };
      dialogMocks.updateRom.mockResolvedValueOnce({ data: reloaded });
      const ui = setup();
      dialogMocks.locale.value = locale;
      ui.emitter.emit("showMatchRomDialog", target);
      await ui.search();
      await ui.confirm();
      const saved = dialogMocks.update.mock.calls[0][0] as typeof reloaded;
      expect(
        resolveDescription({
          manualMetadata: saved.manual_metadata,
          ssMetadata: saved.ss_metadata,
          provider: "screenscraper",
          locale,
        }),
      ).toMatchObject({
        text: "Localized provider",
        source: "screenscraper",
        resolvedLocale: locale,
        match: "exact",
      });
      expect(saved.manual_metadata.descriptions.en).toBe("Saved English");
      expect(
        resolveDescription({
          manualMetadata: {
            descriptions: {
              ...manual.descriptions,
              [locale]: "Manual preferred",
            },
          },
          ssMetadata: provider,
          provider: "screenscraper",
          locale,
        }).source,
      ).toBe("manual");
    },
  );

  it("keeps unavailable preferred text as an explicit English resolution after reload", async () => {
    const reloaded = {
      ...target,
      ss_metadata: {
        text_variants: {
          en: { source_language: "en", summary: "Provider English" },
        },
      },
    };
    dialogMocks.updateRom.mockResolvedValueOnce({ data: reloaded });
    const ui = setup();
    ui.emitter.emit("showMatchRomDialog", target);
    await ui.search();
    await ui.confirm();
    const saved = dialogMocks.update.mock.calls[0][0] as typeof reloaded;
    expect(
      resolveDescription({
        manualMetadata: saved.manual_metadata,
        ssMetadata: saved.ss_metadata,
        provider: "screenscraper",
        locale: "de",
      }),
    ).toMatchObject({
      text: "Saved English",
      source: "manual",
      resolvedLocale: "en",
      match: "english_fallback",
    });
    expect(
      dialogMocks.updateRom.mock.calls[0][0].rom.manual_metadata,
    ).toBeNull();
  });

  it("ignores confirmation completion after another entity has opened", async () => {
    const pending = deferred<{ data: SimpleRom }>();
    dialogMocks.updateRom.mockReturnValueOnce(pending.promise);
    const ui = setup();
    ui.emitter.emit("showMatchRomDialog", target);
    await ui.search();
    await ui.confirm();
    ui.emitter.emit("showMatchRomDialog", { ...target, id: 42 });
    pending.resolve({ data: target });
    await flushPromises();
    expect(dialogMocks.update).not.toHaveBeenCalled();
    expect(dialogMocks.success).not.toHaveBeenCalled();
    expect(
      ui.wrapper.findComponent({ name: "ZADialog" }).props("modelValue"),
    ).toBe(true);
  });
});
