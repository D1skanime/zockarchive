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
  bg_BG: "65f22cc7f02d2ac6d8b0ed2567e9299d14435dc6639da41aa349991e00e3674d",
  cs_CZ: "f5bb2edac0c5a1cf327e9d0ed7071c7cd420bfd96c85e77d45c4d11519a61d4c",
  de_DE: "ff5bc2cb0b743ffe0a9851cb2cf3392fb4272f885a7db5c0f5f23c81b3cfa835",
  en_GB: "2cc0f197b73a359dd4bd07811ab9ddccb294adbc3a48227abadaa54d5cebd077",
  en_US: "ca384c987458b7057bac0e17f95d4186bc5e3aefb8736bcdc60806f7ed438846",
  es_ES: "c31ef90365b7d36e9b226626a82016c26a9c49b941899f4fab9fff89b35c5225",
  fr_FR: "f3d9e530fe3d3c8ba79e604876016fa762ab69deda0ce84d79321347ae784852",
  hu_HU: "abc1935afa40f30214e613220e1d39cd47c54f727e29927c952503a7b8026727",
  it_IT: "b76014a01ab0d3f04161d1a3fe77e277648962de2a0ac86b2c473655f8f02729",
  ja_JP: "d55c8f19da840a1dd18dedf4e8e1c53aa8f6fe04ebf95f09ff9c733e68cd2a12",
  ko_KR: "ea375c4daae7c40dc9512106ce4acb81588ba1c3b49809d910ee823e845d124b",
  pl_PL: "3b15505bad54b903c318fa49182319fe473e156d7872fefa4adb094761a10c04",
  pt_BR: "26554bfcf314095bdcb43d63d4034b5761fdafa32b380a8f7addf95c3df027c7",
  ro_RO: "dbc680d328536d487665af8a0a181cef7ba01264c28be0ac76459f8e2e1e1215",
  ru_RU: "523cd2432cb70ff26ee6242d30e18fa629355b541a13ddee3ca5ccacc977b0d8",
  tr_TR: "b1107750081e93bd23ea85d38f6e05325f46eb3ec5b0164c53ea6f9f7d216650",
  zh_CN: "7003061b2a9641544c76adc963f4f6708e098f4bad0cabc4a8603fcc72a84127",
  zh_TW: "c90eb2ed36feb9ed57fa16edd419aeb8a4e578094631564c13dc27a79f2a62bd",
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
  bg_BG: "08ab67c42d3604d4be7baa69fd6518a5db3174910002a58d8432551c19e5b201",
  cs_CZ: "4a73686c0e5c20cefa3b85e8001d892047ef87cf57d2d816da272f0e836983a7",
  de_DE: "b43e6326f30dcf9ca98789cf75e07e2c4abd3be3ad2b0d88a5d9a4968743e325",
  en_GB: "4a5742808160de5eadf513194cb868fa80d13aceacf33265bea8532dc43ec684",
  en_US: "3a22f39dda67ee3f5532d7c058f983cff7ee3beb276139f9ddb3743b27bf5824",
  es_ES: "ebbd74e4832b2fd787d51ee05a88aaba8edcb0538030e374c8236e6a2bd6750c",
  fr_FR: "3a8d67241c08d35981218a4071294affe696e3426f352a84633f15a3d96f5475",
  hu_HU: "ca467a20b80aa3cad60dc9f989de306063a64243d908ed475c46890b04517ac3",
  it_IT: "a35f91bed66dd6def315b30cfe92574bb78d37c6b9a8f2e7559bc5c5436e0c4f",
  ja_JP: "d0084c85e1d022fb4f2e7589d18631bd614c018f2e09cae693992d16814768af",
  ko_KR: "0ab35cf7544f775b4770ff60eefd6fa42df97ce7a376fca419c3d9a17fb8aab7",
  pl_PL: "bcf8a82cb88396e39858255e85bcd6ff72797879142b2e8002fd4fe6860ef3c5",
  pt_BR: "baf1c1db1ccc210bf228639459177f500548dbea5b1007511a75a8aba283f098",
  ro_RO: "5a9d089656012f971771262afb5af91de36164599ade561218e1d6c0014854c1",
  ru_RU: "dde1d403634b15214a34d1bcae3ea7916b136892b15f5536825ff530f4247a22",
  tr_TR: "a66a1be1c9918a4ddbf2a4141aa3a0a080a698001a0cbef2e72aaa03fe033209",
  zh_CN: "48c0bc659e300985ba2e61586522103ac7aefb878e3723dbb1fe8e88397368b7",
  zh_TW: "e941bbaea0825e8c5721484518eeae663dd414059cc5984ad662b8abc8c2c7fd",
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
