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
  bg_BG: "1c81be43982e6722568e86fc6ab4f6b2199861b70550bb2af5e2297ec190245d",
  cs_CZ: "1090e662cde1ce40224debe6f79a4b59cf86e573ad1c72ae4cd99b402a2ed1cb",
  de_DE: "bfd6901b9e302afd0abeae59ade9b87385efd1e1889053b025e20072a80460f2",
  en_GB: "b4cab7c8d15524e586470226168d840f17c071e3f459b726abf50b6fd9765304",
  en_US: "3d38826aace7604bebf4b9b7abfb89e63cd121ea602266637c9a12c3cb40b20c",
  es_ES: "02d2d546a2def74c8b28f5f003a8cab8abb4e928e54f412af8c07ec8b7a68606",
  fr_FR: "2d4307f149d62442fc52f98a65e445525a377d22246a390e9409042b91377dcd",
  hu_HU: "cfb1e824d2905a2d95221da95ad7c47d0467be45befc5151c934035f40134204",
  it_IT: "d5ed3cde225edf86c50ded470353062ee10258bce3ee1ecbbfb05befed2c6090",
  ja_JP: "971715a2aafa0bd530422e82d1444c37e6104965b8f049801293abc9eb4de26c",
  ko_KR: "6d28566db22411a23b10bbd822c09ce905bafd4232b6f2e384c46c4b1c3f7028",
  pl_PL: "4802ba339e78484772c7ec8e896d29d3cf2acac9cd957d40c4eb0ce56d084681",
  pt_BR: "87bfb35ebab5fa05d24f8db8f4d9c8de63b97b289143d519c4252402eda9dbc4",
  ro_RO: "4bf7106afa95d9c99ec2ae5b9f962a2c8a5705b564bef50dc512fb051b62bd26",
  ru_RU: "99630be710f18428f4f393caeeeeab61107c09fe5b0802eb8e17759ce7edb391",
  tr_TR: "21daff6bc2b6ceb0457346f4d2dddab255336ceef19e60a6223558fb67a032c7",
  zh_CN: "5a7bf7bcaf09500a316538886b8497c82d6d01aeec19e0fef0cbf48ef40e5fae",
  zh_TW: "37edbf656ebae94cd6282e0315d540f95c2f29ca81285ec74d60cb09d7f97535",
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
