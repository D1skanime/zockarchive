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
  bg_BG: "d75d695a8d462656d7eefbb3d01dc62756fe15acc957195d230950da5ffd5415",
  cs_CZ: "4ce240d4b57db98df4fa3f49f73b53fca40f7ad093d90ca1aa710e793ca9526e",
  de_DE: "1d6e55ba88096a8251b67e63b4245e8f3b21715737f2427f0267e6377d663338",
  en_GB: "b1eb12280103fe3d146fa9358f8b843d6e99d5e0c55d58b959d464a1d5f2b648",
  en_US: "992111c408a2b8588296a98710f5edb29a86b97f295cab70cb54d7bd869b3890",
  es_ES: "c166a57b9c879a5a97293c8e84d61c9e65ed4b2fd16349808c4ba3c916c75d54",
  fr_FR: "b9b4650db98fa5b640228b6b48c47eea759d17e07facb9d1080c9f4820eb5ee7",
  hu_HU: "b65c6110a28ccb5b82a25298a0405ce97a02eeee4ce3e8e29f0b861ee60c86ea",
  it_IT: "aa89b5cb225f3add7f6116eea0b56b33b44c1680cb83e091c6f0d611b4064a69",
  ja_JP: "a8052eaa3bbb43b35cd29894dc252127a7083c4f44208c397a35fca84058493b",
  ko_KR: "11917fd461ec06b744f2c876e972810a0527421c114dbf67f381bd3bcb88fe95",
  pl_PL: "77edfcadf62590e603d91f42fd279de6b97d20ff08d7bbdf0748a1a1e293eb3f",
  pt_BR: "7292a30b6153c05494e7b1e081b900f36d3f373496a5ce00615fd4eec4304fb7",
  ro_RO: "d516b80013149bcfdd165ead60e8ef0a5139347ad3d10f0c8e2aafebcf128f76",
  ru_RU: "e99915d7de340c6b72ba0657764f317f5bc12b2a815b47680159d47e2ad25b25",
  tr_TR: "54a3e5ddca0f75209fa2118358685520b1cb8968bc3d11defe4ecfc7569012b3",
  zh_CN: "3b048e416b79c4f6cd3469272c23061f2d2ee43a8d2d1e47f4eb78e604c901df",
  zh_TW: "413e959e9a821746dd5a6e51eb307f1491f189157f88eb8a6105579dbbab76b9",
};
const approvedRomDigests: Record<string, string> = {
  bg_BG: "0b477f65c9feec3e4b238bb9c0247c23648fae38a09b35d36247baf48017041f",
  cs_CZ: "8905a286ff58529e097cf5a0057e094c4235e29047195a4e5fdc7ab310c3f406",
  de_DE: "216f669a20bd8d679230347d809827a38387114a68892e9ae40c062c991adaa2",
  en_GB: "9cbcdf6f69fc97bba6ef5e8c8af593145661ddc2c7717f4976c2a78d93889bdd",
  en_US: "277494992f77f35873250dc7ec1f8b26eb4328a0d4091d205d54ac5971873164",
  es_ES: "6f10853cac47b04b5975c01fc281b8fddaaacd2048dec4cc05bcafe6a1a3558c",
  fr_FR: "65a3b4276644656e053f97fcf34ba63e596ddf7c8ef1479fa0da13a563f7908a",
  hu_HU: "405578927c3830483ea9140533b44b92a209d1526a6316c4c693db5334688331",
  it_IT: "92a4c6fc3d063b2189bda850dd3602a483cf25304a2f96089a79fc6507f53a9c",
  ja_JP: "3802b64a7477c95abb75d8caabaa16039e26e9184dd2cf449c56b7c2bf8b4899",
  ko_KR: "3ff2f886b562e19937a8fcbf7fec768384a5824d514d5484f05a96958d5d8c8d",
  pl_PL: "0a8fe1089d18ef300b75574c3744097f5976090a1e38b44467d5fe3e8af125a8",
  pt_BR: "64e31f70d6bd4e3118259a727ea5eef252d28cad8b0507d6fa1fdc49a73ce761",
  ro_RO: "bd1975ca05ed42b1471931e69c3911e380f2bba49ec97f72bdeb8dd96301ddce",
  ru_RU: "85605a05402812b8e62b2a1e357e490955fcd5e31ec83220a309e8529ec6ed7a",
  tr_TR: "c141845a134b33ead75face6941baf697d6d626f0ae443126a42536c722ee8f7",
  zh_CN: "d06fc13d61a5dfcab96b973922b066458ed0b4e58dc893af9de08f60530f711a",
  zh_TW: "36f33284b3a59fac28c62028b6c15b95b2151d705133fe4ced779b22a72034ca",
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
