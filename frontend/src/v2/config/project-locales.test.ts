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
  bg_BG: "23d0e26f7c22718d3948a5e864d532a96f9690c4adefb6a78cac0e421d15dfb8",
  cs_CZ: "04578245013eaf3e5aa375b015e1df039a6f93b0bab01e843bebabc3b1e0bfd7",
  de_DE: "9f2c35d08c1d80763f881339233aad90a79041800aaded7d88ac3fd85deef678",
  en_GB: "90b4cf64db1a821635e74f19b4287ee7afc51d741bbababd7321026277b2c991",
  en_US: "06b8defc20635e43790047cd80c44e4f4928f011a1770f73e34b6105fa6bf34d",
  es_ES: "3ff9560cdf412e2adf4b12bcf2f3f97c93a44b44876153645b1bb8ba5fe64225",
  fr_FR: "a4c9dcd2a54cba8808a012210468ed6c2c0575f69b1d0aad73395a9f2d175823",
  hu_HU: "b9dd2c6525522560ab6199c309eb5d7efeb5b89f8e84f17f9fb61b478e19033c",
  it_IT: "57cbd3d40ab9dce0a8614e6b7b5ef671ebce306d9f894fdcc12615dbf0bf0265",
  ja_JP: "f73a7d1d6210a4c4cc67865b02ca72596020b323c3a4e85cfff45eb092c2504a",
  ko_KR: "e629e5891aad50b4c86e3d779987a37f2654eb1a54e76d84f2a47e04913b3600",
  pl_PL: "48d80abbd2ef559c523dcdd7aea7c93dc38a42446dac0cb0c96c93665875754d",
  pt_BR: "daf7c4072ba64c8a19f5d7e079e71578985cc733b2c04fcf622e26027fc8e67c",
  ro_RO: "fe49ee3ad92b687fdf9fa63105bc56d97bd5578a01db12c78de1346f74554b4f",
  ru_RU: "ee571b37bb71fdff1452ac92b56d811d2bdffd2dfe9d1f9d9f2afe21515562b4",
  tr_TR: "374a795f7e128774db4b101b75067eacf715a189978de543830340d24405d968",
  zh_CN: "83f2b51e1ab8ff8d8d6f8085ac0ae8733c0ade5a1e87eb62cfe9bc96586395be",
  zh_TW: "c59e2a3af0d2ecfa1f1554b3f8d828276af5506d0aa6922967e4b4165ebc5034",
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
