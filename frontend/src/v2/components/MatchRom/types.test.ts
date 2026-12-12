import { describe, expect, it } from "vitest";
import {
  firstAvailableCover,
  getMatchSources,
  getPcCandidateCover,
  learningReasonKey,
  learningReasonKeys,
  steamGridDbGameUrl,
  type MatchSearchRom,
} from "./types";

describe("Learning reason codes", () => {
  it("maps the normalized correction reason to the localized message key", () => {
    expect(learningReasonKey("learned_from_correction")).toBe(
      "rom.learning-reason-learned-from-correction",
    );
  });

  it("leaves unknown stored reasons available for the caller to display", () => {
    expect(learningReasonKey("operator supplied explanation")).toBeNull();
  });

  it("maps the visible generalized-evidence reasons and filters unknown codes", () => {
    const candidate = {
      name: "Diablo III: Reaper of Souls",
      platform_id: 1,
      is_unidentified: false,
      is_identified: true,
      learning_reasons: [
        "independent_confirmed_contexts",
        "positive_evidence_profile",
        "insufficient_confirmed_examples",
        "operator supplied explanation",
      ],
    } satisfies MatchSearchRom;

    expect(learningReasonKeys(candidate)).toEqual([
      "rom.learning-reason-independent-confirmed-contexts",
      "rom.learning-reason-positive-evidence-profile",
      "rom.learning-reason-insufficient-confirmed-examples",
    ]);
  });
});

describe("PC metadata match provider media", () => {
  it("builds a provider-native SteamGridDB game link only for a real ID", () => {
    const candidate = {
      name: "Demon's Souls",
      platform_id: 1,
      is_unidentified: false,
      is_identified: true,
      sgdb_id: 37584,
    } satisfies MatchSearchRom;

    expect(steamGridDbGameUrl(candidate)).toBe(
      "https://www.steamgriddb.com/game/37584",
    );
    expect(steamGridDbGameUrl({ ...candidate, sgdb_id: null })).toBeNull();
  });

  it("keeps Steam covers attributed to Steam", () => {
    const candidate: MatchSearchRom = {
      name: "The Witcher 3: Wild Hunt - Blood and Wine",
      platform_id: 1,
      is_unidentified: false,
      is_identified: true,
      steam_url_cover: "https://cdn.example/steam-cover.jpg",
    };

    expect(firstAvailableCover(candidate)).toBe(
      "https://cdn.example/steam-cover.jpg",
    );
    expect(getMatchSources(candidate)).toEqual([
      {
        name: "Steam",
        logo_path: "/assets/scrappers/steam.svg",
        url_cover: "https://cdn.example/steam-cover.jpg",
      },
    ]);
  });
});

describe("PC candidate cover mapping", () => {
  it.each([
    ["igdb", "igdb_url_cover"],
    ["steam", "steam_url_cover"],
    ["moby", "moby_url_cover"],
    ["sgdb", "sgdb_url_cover"],
    ["launchbox", "launchbox_url_cover"],
    ["screenscraper", "ss_url_cover"],
    ["flashpoint", "flashpoint_url_cover"],
    ["libretro", "libretro_url_cover"],
  ] as const)("maps %s covers to %s", (provider, field) => {
    const coverUrl = "https://cdn.example/" + provider + "-cover.jpg";
    const cover = getPcCandidateCover({
      provider,
      media: [
        { kind: "screenshot", url: "https://cdn.example/shot.jpg" },
        { kind: "artwork", url: "https://cdn.example/art.jpg" },
        { kind: "cover", url: coverUrl },
      ],
    });

    expect(cover).toEqual({ field, url: coverUrl });

    const matchedRom: MatchSearchRom = {
      name: provider,
      platform_id: 1,
      is_unidentified: false,
      is_identified: true,
      [field]: cover?.url,
    };
    expect(firstAvailableCover(matchedRom)).toBe(coverUrl);
    expect(getMatchSources(matchedRom)[0]?.url_cover).toBe(coverUrl);
  });

  it("ignores candidates without a cover media entry", () => {
    expect(
      getPcCandidateCover({
        provider: "steam",
        media: [
          { kind: "screenshot", url: "https://cdn.example/shot.jpg" },
          { kind: "artwork", url: "https://cdn.example/art.jpg" },
          { kind: "logo", url: "https://cdn.example/logo.jpg" },
          { kind: "fan_art", url: "https://cdn.example/fan-art.jpg" },
          { kind: "video", url: "https://cdn.example/video.mp4" },
        ],
      }),
    ).toBeNull();
  });

  it("ignores unknown providers even when they contain a cover", () => {
    expect(
      getPcCandidateCover({
        provider: "unknown",
        media: [{ kind: "cover", url: "https://cdn.example/cover.jpg" }],
      }),
    ).toBeNull();
  });
});
