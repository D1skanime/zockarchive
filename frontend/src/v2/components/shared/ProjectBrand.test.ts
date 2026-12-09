import { mount, flushPromises } from "@vue/test-utils";
import { shallowMount } from "@vue/test-utils";
import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it, vi } from "vitest";
import AppNav from "@/v2/components/AppShell/AppNav.vue";
import AboutDialog from "@/v2/components/Dialogs/AboutDialog.vue";
import NewVersionBanner from "@/v2/components/Notifications/NewVersionBanner.vue";
import AuthCard from "@/v2/components/shared/AuthCard.vue";
import ProjectBrand from "@/v2/components/shared/ProjectBrand.vue";
import VersionTag from "@/v2/components/shared/VersionTag.vue";

describe("ProjectBrand", () => {
  it.each(["auth", "about"] as const)(
    "renders transparent %s artwork without extra focus stops",
    (variant) => {
      const wrapper = mount(ProjectBrand, { props: { variant } });
      expect(wrapper.get(".project-brand__wordmark").attributes("src")).toBe(
        variant === "auth"
          ? "/assets/zockarchive/wordmark-auth.webp"
          : "/assets/zockarchive/wordmark-header.webp",
      );
      expect(wrapper.get("img").attributes("alt")).toBe("ZockArchive");
      expect(wrapper.find("a, button, [tabindex], [role]").exists()).toBe(
        false,
      );
    },
  );

  it("uses one emblem and readable native text in navigation", () => {
    const wrapper = mount(ProjectBrand, { props: { variant: "navigation" } });
    expect(wrapper.findAll("img")).toHaveLength(1);
    expect(wrapper.get(".project-brand__mark").attributes("alt")).toBe("");
    expect(wrapper.get(".project-brand__mark").attributes("src")).toBe(
      "/assets/zockarchive/mark-header.webp",
    );
    expect(wrapper.get(".project-brand__name").text()).toBe("ZockArchive");
    expect(wrapper.find(".project-brand__wordmark").exists()).toBe(false);
    expect(wrapper.find("a, button, [tabindex], [role]").exists()).toBe(false);
  });

  it("allows the home link owner to suppress redundant announcements", () => {
    const wrapper = mount(ProjectBrand, {
      props: { variant: "navigation" },
      attrs: { "aria-hidden": "true" },
    });
    expect(wrapper.attributes("aria-hidden")).toBe("true");
  });
});

vi.mock("vue-i18n", () => ({
  useI18n: () => ({ t: (key: string) => key }),
}));
vi.mock("@/v2/composables/useNavDestinations", () => ({
  useNavDestinations: () => ({ destinations: [], activeId: "home" }),
}));
vi.mock("vue-router", async (importOriginal) => ({
  ...(await importOriginal<typeof import("vue-router")>()),
  useRoute: () => ({ name: undefined }),
}));
const heartbeatVersion = vi.hoisted(() => ({ value: "v1.2.3" }));

function failedJsonResponse(status: number): Response {
  return new Response(JSON.stringify({}), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

vi.mock("@/v2/data/adapters/legacy/stores/heartbeat", () => ({
  default: () => ({ value: { SYSTEM: { VERSION: heartbeatVersion.value } } }),
}));

afterEach(() => {
  heartbeatVersion.value = "v1.2.3";
  localStorage.removeItem("ui.dismissedVersion");
  vi.restoreAllMocks();
});

describe("brand consumers", () => {
  it("uses the shared auth glass tokens instead of a fixed dark canvas", () => {
    const source = readFileSync(
      "src/v2/components/shared/AuthCard.vue",
      "utf8",
    );
    expect(source).toContain("var(--r-color-auth-glass)");
    expect(source).toContain("backdrop-filter");
    expect(source).not.toContain("var(--r-color-canvas-bg-deep) 65%");
  });
  it("renders auth identity while preserving form slot and frame", () => {
    const wrapper = shallowMount(AuthCard, {
      slots: { default: '<input aria-label="Username" />' },
      global: {
        stubs: {
          ProjectBrand: false,
          ZACard: { template: "<div><slot /></div>" },
        },
      },
    });
    expect(wrapper.get(".project-brand__wordmark").attributes("alt")).toBe(
      "ZockArchive",
    );
    expect(wrapper.find("input").exists()).toBe(true);
    expect(wrapper.find("r-img-stub").exists()).toBe(false);
  });

  it("retains one localized home link with decorative navigation text", () => {
    const wrapper = shallowMount(AppNav, {
      global: {
        stubs: {
          ProjectBrand: false,
          RouterLink: { props: ["to"], template: '<a :href="to"><slot /></a>' },
        },
      },
    });
    const home = wrapper.get("a");
    expect(home.attributes("href")).toBe("/");
    expect(home.attributes("aria-label")).toBe("common.home");
    expect(home.get(".project-brand").attributes("aria-hidden")).toBe("true");
    expect(home.get(".project-brand__name").text()).toBe("ZockArchive");
    expect(wrapper.find("r-img-stub").exists()).toBe(false);
  });

  it("uses project docs without presenting an unverified community link", () => {
    const wrapper = shallowMount(AboutDialog, {
      global: {
        provide: { emitter: { on: vi.fn(), off: vi.fn() } },
        stubs: {
          ProjectBrand: false,
          ZADialog: {
            template:
              "<section><slot name='header' /><slot name='content' /></section>",
          },
        },
      },
    });
    const links = wrapper.findAll("a");
    expect(
      links.some(
        (link) =>
          link.attributes("href") ===
          "https://github.com/D1skanime/zockarchive/tree/main/docs",
      ),
    ).toBe(true);
    expect(
      links.some((link) =>
        link.attributes("href")?.startsWith("https://discord.com"),
      ),
    ).toBe(false);
    expect(wrapper.find("r-img-stub").exists()).toBe(false);
    wrapper.unmount();
  });
});

describe("rendered release identity", () => {
  it("links the actual heartbeat version in VersionTag and About", () => {
    const tag = mount(VersionTag, { props: { link: true } });
    expect(tag.text()).toBe("v1.2.3");
    expect(tag.get("a").attributes("href")).toBe(
      "https://github.com/D1skanime/zockarchive/releases/tag/v1.2.3",
    );
    const about = shallowMount(AboutDialog, {
      global: {
        provide: { emitter: { on: vi.fn(), off: vi.fn() } },
        stubs: {
          ZADialog: { template: "<section><slot name='content' /></section>" },
        },
      },
    });
    expect(about.get("a").attributes("href")).toBe(
      tag.get("a").attributes("href"),
    );
    expect(about.get("a").text()).toContain("v1.2.3");
    about.unmount();
  });

  it.each(["development", "not-a-semver"])(
    "does not request releases for the non-semver %s heartbeat",
    async (version) => {
      heartbeatVersion.value = version;
      const fetch = vi.spyOn(globalThis, "fetch");
      const wrapper = shallowMount(NewVersionBanner, {
        global: { stubs: { ZABtn: { template: "<button><slot /></button>" } } },
      });

      document.dispatchEvent(new Event("network-quiesced"));
      await flushPromises();

      expect(fetch).not.toHaveBeenCalled();
      wrapper.unmount();
    },
  );

  it("keeps a missing latest release quiet and hidden", async () => {
    const fetch = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(failedJsonResponse(404));
    const consoleError = vi
      .spyOn(console, "error")
      .mockImplementation(() => {});
    const wrapper = shallowMount(NewVersionBanner, {
      global: { stubs: { ZABtn: { template: "<button><slot /></button>" } } },
    });

    document.dispatchEvent(new Event("network-quiesced"));
    await flushPromises();

    expect(fetch).toHaveBeenCalledWith(
      "https://api.github.com/repos/D1skanime/zockarchive/releases/latest",
    );
    expect(consoleError).not.toHaveBeenCalled();
    expect(wrapper.find(".r-v2-new-version").exists()).toBe(false);
    wrapper.unmount();
  });

  it("diagnoses a non-404 latest-release failure without showing a banner", async () => {
    const fetch = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(failedJsonResponse(500));
    const consoleError = vi
      .spyOn(console, "error")
      .mockImplementation(() => {});
    const wrapper = shallowMount(NewVersionBanner, {
      global: { stubs: { ZABtn: { template: "<button><slot /></button>" } } },
    });

    document.dispatchEvent(new Event("network-quiesced"));
    await flushPromises();

    expect(fetch).toHaveBeenCalledOnce();
    expect(consoleError).toHaveBeenCalledWith(
      "Failed to fetch latest version from GitHub",
      expect.objectContaining({
        message: "GitHub latest-release request failed with status 500",
      }),
    );
    expect(wrapper.find(".r-v2-new-version").exists()).toBe(false);
    wrapper.unmount();
  });

  it("removes the lifecycle listener after its request and during unmount", async () => {
    const fetch = vi.spyOn(globalThis, "fetch").mockResolvedValue({
      status: 200,
      ok: true,
      json: async () => ({
        tag_name: "v1.3.0",
        published_at: "2020-01-01T00:00:00Z",
      }),
    } as Response);
    const wrapper = shallowMount(NewVersionBanner, {
      global: { stubs: { ZABtn: { template: "<button><slot /></button>" } } },
    });

    document.dispatchEvent(new Event("network-quiesced"));
    await flushPromises();

    expect(fetch).toHaveBeenCalledWith(
      "https://api.github.com/repos/D1skanime/zockarchive/releases/latest",
    );
    document.dispatchEvent(new Event("network-quiesced"));
    await flushPromises();
    expect(fetch).toHaveBeenCalledOnce();

    wrapper.unmount();
    document.dispatchEvent(new Event("network-quiesced"));
    await flushPromises();
    expect(fetch).toHaveBeenCalledOnce();
  });
});
