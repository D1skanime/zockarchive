import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { createI18n } from "vue-i18n";
import mediaBaseline from "./__tests__/media-locales.baseline.json";
import baseline from "./project-locales.baseline.json";

const root = resolve(process.cwd(), "src/locales");
const normalize = (value: string) =>
  value.replace(/RomM|PGDP|ZockArchive/g, "<PRODUCT>");
const digest = (value: unknown) =>
  createHash("sha256")
    .update(normalize(JSON.stringify(value)))
    .digest("hex");
const approvedSettingsDigests: Record<string, string> = {
  bg_BG: "a547d56f350e86b8a73cb1902519c5af5d74a1a8e81fc7a1317f77e1f18f1a86",
  cs_CZ: "f5152764e826ba78a13cd989545dbe563d9fad1d69b748120059ce1eb015c0c1",
  de_DE: "99e588ddb83025eb7e6ef0295ef6b0b0f756e056dd242f1d677ddcec713961d1",
  en_GB: "19cef7f8956c685c951ec1d37013bce7151cc91cfae04e6f434ba253b07e84da",
  en_US: "27eb658eee7667ee299942b8d198deeeb2f09626db436b79b0dff28d62fbd8a7",
  es_ES: "28c1eb5f6fa930430ba364d54e7790c77339d35461d1d80e688c1d028bcb789f",
  fr_FR: "c734acd7beb13e17c31006f49612344380bd6349a98df4ee15543667ae0bf5de",
  hu_HU: "c9c1e1962cfefe8937d08878fafeb3b6583c2b82f016fa4271de1250264332d0",
  it_IT: "569376a86969dc4dc09e5b902c312382b8170bf284d23a517b7e1747a7aee79e",
  ja_JP: "75bd9241a93109dc667b6e9335285e7fed458643f865b1b49861f66ea4f24432",
  ko_KR: "e4b32d72ffe0985399cfd3a3f2d3a592f5ad612f6fcbe8398570ed91dd4554f0",
  pl_PL: "45f32625fb284826d223761fcba671955de1d57c12f981022d3e7469098a6e18",
  pt_BR: "40adebac865d0130b853c34af30d5752d6f8ac5b13fd9cb28117532bfb022a19",
  ro_RO: "307b5ea3d397c5d19a736ecd8a685e8837c77f0954a9a0e339c231eca6699741",
  ru_RU: "f9b5c1fbd97d23e5261a0f268af8059e5f3d1c0c80965ce9b531686a893d1fea",
  tr_TR: "323d154822fd30464ad68c84c311af53a8228ce01897150f2436d1d3b032811d",
  zh_CN: "85cb9252ce75443ff7c647a205cd81926c39dcce25cd806d484c0fd3480ef2f3",
  zh_TW: "8ea130ae55f47e983fbbfccaf7ae5aac26959b27a16d11156f86ae8420ac8d99",
};
const approvedRomDigests: Record<string, string> = {
  bg_BG: "f2762cb2023eeabde54e0b22b5e2ff95849f5962b5ebe0f779f8cc9c67443a85",
  cs_CZ: "062b8d2b1f0e7553d809a0f0c65d7041cdb8c2d99e210d6048b67b9f2fe9b0c3",
  de_DE: "3b493af9b8821615ffb00f690f9d4988c6290f7e2bdc8acd9f4cbabcf4335bba",
  en_GB: "35e3a481606bd7f0ad82e66552a62d53d07478504870d3f10db2f34371d9a245",
  en_US: "805b457a6c270cc7e4b1d12d87051867792ec9752c2592ad7a3e9eec5171b4f4",
  es_ES: "afeb0fef0f74140ef7c447a576dc8abca20914f7758c38e7ad7afc72d6ab0dea",
  fr_FR: "9bfaaf4158b533a0ff2f31ba84eb21ef49cb0a193dc26055da5bd2ce4d426240",
  hu_HU: "3e6420b66c456151edc79087492eafa67fa8ebcb3159c24a1f328e985bf9c41e",
  it_IT: "6d55316a482d6481d4377566d562f7fb1a87380989a2f70f3c14b2bc735cd736",
  ja_JP: "d849a6fad024832f0bb256ef02fabb61246a1adbc297821fe7eba979fa8ff223",
  ko_KR: "ee8cf0c8135bbbd64798a06809a798e6143ca7ad0fbbb080390358d16c66c241",
  pl_PL: "286e19ec8f827a1d3ec4c41b7c842e9057a7e37d8f4847a9c5fc9e5b55a34843",
  pt_BR: "d074d39f01b0e7d34d25f8da8393880a2b1e1242e98755318d8491392ed5329b",
  ro_RO: "d3d40185e7c5c3007186f5660c1d3d6132270774ccf04b71e7a693a037fc6bb4",
  ru_RU: "4486902eb92a72a3251eff73e70e202ba198166a43f7403d6a4e1eda4b5b935a",
  tr_TR: "cee453e46f6329229d23529591990a09535e9b84163f8a472f72d2f63de009ec",
  zh_CN: "10c984410cb3b84debb8c49b0e4bb169bebe82983696cf5e05def493d33b2e8b",
  zh_TW: "d7fdc0ba5a7b3da1ddb3b31e525334aa25f157994d905ed7ef6fbeb2b3c844db",
};
const approvedScanDigests: Record<string, string> = {
  bg_BG: "1a0441bf49242d4087dead31321c29105004a66b537c2b1acf4e5b17cfd1e46d",
  cs_CZ: "13b7e09833756caa71173b5d24e00a0835f71a654b27186f8a03129348f201d7",
  de_DE: "0961ecf07b7a2d95904717998519c20966e6d982b5681b2f804aeeba31e5906b",
  en_GB: "1b8e66b188d9cf5588596f70109e79372546824a99f69e4abbdf8aad7946921d",
  en_US: "ed1a47929660a41e0c1bdf0d4f546dda4581f754f3746c49c8ce6c4d6b8ea5f2",
  es_ES: "3f86b4b2e59c3cbf6e7df1d5c1b5ae94106db8a4c6a59d44dd436a487ff96a4d",
  fr_FR: "dc1b25d9d1ed093cddeb5ce7deafa953d0e15707043f05d33429222f946b41c6",
  hu_HU: "48cbbe93c2defbdd96b6811258046e3891705056fbc452aec98c6296d19dee13",
  it_IT: "84361323a62d5936b9f1f5fe5db2931bcf0f319da71d6fe7e6b74a8c113a7d50",
  ja_JP: "0eb33838167577d4ed16b0692159e0f32d9a55246d98630f5b93b77bad39e33d",
  ko_KR: "2b35aa2a8369ed646be6575655074c486b6c368a6389b9f8be02bc4d4083225b",
  pl_PL: "fae10ac22e15c7b641e4354635193e47ea73774552b158ec5dd2a0cd589931a3",
  pt_BR: "efbb2166cdf2f24be037239e02d7ffbd37e7f83cbd851bdcb753dc0b825d675a",
  ro_RO: "857f0f24271611ac7b4779d5c3771cf4c7fe03aea57882a15d51fef9488064d7",
  ru_RU: "f9dfaf3951902d269a54571edb8dfcdeaf1bed52968b3849400040c94dcf5fd2",
  tr_TR: "9fc3e7f4820ce183ee3de0e88f5583d913fd410e00c297933753d86eaba24a20",
  zh_CN: "7df95c60bbc56b3222817a19fc9efd154714f8029e88548be2fb763123a94417",
  zh_TW: "6a419cc8ea9da71d4a116db550828dfa48f7213a06a4181f4a9491a1852b62bf",
};

describe("localized product identity", () => {
  it("covers all eighteen supported languages", () => {
    expect(
      readdirSync(root)
        .filter((name) => /^[a-z]{2}_[A-Z]{2}$/.test(name))
        .sort(),
    ).toEqual(Object.keys(baseline).sort());
    expect(Object.keys(baseline)).toHaveLength(18);
  });

  for (const [locale, namespaces] of Object.entries(baseline)) {
    it(`${locale} preserves every key and all non-brand semantics`, () => {
      for (const [namespace, contract] of Object.entries(namespaces)) {
        const values = JSON.parse(
          readFileSync(resolve(root, locale, `${namespace}.json`), "utf8"),
        );
        // Complete normalized values preserve translations, interpolation, HTML and plural branches.
        const approvedMediaDigests = mediaBaseline as Record<
          string,
          Record<string, string>
        >;
        expect(digest(values), namespace).toBe(
          (namespace === "rom" ? approvedRomDigests[locale] : undefined) ??
            (namespace === "scan" ? approvedScanDigests[locale] : undefined) ??
            approvedMediaDigests[locale]?.[namespace] ??
            (namespace === "settings"
              ? approvedSettingsDigests[locale]
              : undefined) ??
            contract.digest,
        );
        for (const key of contract.brandedKeys) {
          expect(values[key], `${namespace}.${key}`).toContain("ZockArchive");
          expect(values[key], `${namespace}.${key}`).not.toMatch(/RomM|PGDP/);
        }
      }
    });
  }

  it("renders recovery, interpolation and plural copy through vue-i18n", () => {
    const load = (namespace: string): Record<string, string> =>
      JSON.parse(
        readFileSync(resolve(root, "en_US", `${namespace}.json`), "utf8"),
      );
    const i18n = createI18n({
      legacy: false,
      locale: "en_US",
      messages: {
        en_US: {
          rom: load("rom"),
          setup: load("setup"),
          settings: load("settings"),
        },
      },
    });
    expect(i18n.global.t("setup.assign-folder", { folder: "Games" })).toBe(
      "Assign Games to a ZockArchive platform",
    );
    expect(i18n.global.t("rom.remove-from-catalog-body", { n: 2 }, 2)).toBe(
      "Remove 2 games from ZockArchive's catalog.",
    );
    expect(i18n.global.t("rom.download-failed-description")).toBe(
      "ZockArchive could not continue this file. Check your connection and folder permission, then retry.",
    );
    expect(
      i18n.global.t("settings.config-file-parse-error-desc", {
        error: "Invalid syntax",
      }),
    ).toContain("Details: Invalid syntax");
  });

  it("renders the approved provider media publication detail in every locale", () => {
    const detail = "Media publication rejected";

    for (const locale of Object.keys(baseline)) {
      const rom = JSON.parse(
        readFileSync(resolve(root, locale, "rom.json"), "utf8"),
      ) as Record<string, string>;
      const message = rom["match-media-publication-failed"];
      const i18n = createI18n({
        legacy: false,
        locale,
        messages: { [locale]: { rom } },
      });

      expect(message, `${locale}.rom.match-media-publication-failed`).toEqual(
        expect.any(String),
      );
      expect(message.trim()).not.toBe("");
      expect(message).toContain("{detail}");
      expect(
        i18n.global.t("rom.match-media-publication-failed", { detail }),
      ).toContain(detail);
      expect(
        i18n.global.t("rom.match-media-publication-failed", { detail }),
      ).not.toContain("{detail}");
    }
  });
});
