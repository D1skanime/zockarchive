import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  scheduleBackgroundRotation,
  selectedBackgroundAudioTracks,
} from "@/v2/composables/useGameDetailsMedia";

describe("GameDetails", () => {
  it("keeps primary metadata labels translated while provider identities stay raw", () => {
    const readRomLocale = (locale: string) =>
      JSON.parse(
        readFileSync(`src/locales/${locale}/rom.json`, "utf8"),
      ) as Record<string, string>;
    const enUS = readRomLocale("en_US");
    const enGB = readRomLocale("en_GB");
    const deDE = readRomLocale("de_DE");
    const frFR = readRomLocale("fr_FR");

    for (const key of [
      "companies",
      "genres",
      "themes",
      "main-developer",
      "publishers",
      "pc-release",
    ]) {
      expect(enUS[key]).toBeTruthy();
      expect(enGB[key]).toBe(enUS[key]);
      expect(deDE[key]).toBeTruthy();
      expect(frFR[key]).toBeTruthy();
    }

    expect(deDE["description-source-provider"]).toBe(
      "Quelle: Metadatenanbieter",
    );
    expect(frFR["description-source-provider"]).toBe(
      "Source : métadonnées du fournisseur",
    );
    expect(deDE["description-source-manual"]).toBe(
      "Quelle: manuelle Metadaten",
    );
    expect(frFR["description-source-manual"]).toBe(
      "Source : métadonnées manuelles",
    );
    expect(enUS["provider-igdb-id"]).toBe("IGDB ID");
    expect(enUS["provider-steam-id"]).toBe("Steam App ID");
  });

  it("passes the current parent ROM id to OverviewTab", () => {
    const source = readFileSync("src/v2/views/GameDetails.vue", "utf8");

    expect(source).toContain(':parent-rom-id="currentRom.id"');
  });

  it("derives overview screenshots from selected owned-media placements", () => {
    const source = readFileSync("src/v2/views/GameDetails.vue", "utf8");
    const overviewData = readFileSync(
      "src/v2/composables/useGameDetailsOverviewData.ts",
      "utf8",
    );

    expect(source).toContain("selectedOverviewScreenshots");
    expect(overviewData).toContain('placement.surface === "overview"');
    expect(overviewData).toContain('media?.role === "screenshot"');
    expect(source).toContain(':screenshots="selectedOverviewScreenshots"');
  });

  it("labels the PC download tab for players instead of the internal model", () => {
    const source = readFileSync("src/v2/views/GameDetails.vue", "utf8");

    expect(source).toContain('label: t("rom.game-downloads")');
  });

  it("loads archive-set policy before enabling PC downloads", () => {
    const viewSource = readFileSync("src/v2/views/GameDetails.vue", "utf8");
    const downloadSource = readFileSync(
      "src/v2/composables/useGameDownloadDetails/index.ts",
      "utf8",
    );

    expect(downloadSource).toContain("download-archive-sets");
    expect(downloadSource).toContain('archiveSetsState.value = "loading"');
    expect(downloadSource).toContain('archiveSetsState.value = "ready"');
    expect(downloadSource.indexOf("download-archive-sets")).toBeLessThan(
      downloadSource.indexOf('archiveSetsState.value = "ready"'),
    );
    expect(viewSource).toContain(':archive-sets="archiveSets"');
    expect(viewSource).toContain(':archive-sets-state="archiveSetsState"');
  });

  it("keeps the patcher tab out of PC game details", () => {
    const source = readFileSync("src/v2/views/GameDetails.vue", "utf8");

    expect(source).toContain(
      '...(!isPcRom.value ? [{ id: "patcher", label: t("common.patcher") }] : [])',
    );
    expect(source).toMatch(
      /<PatcherTab\s+v-if="tab === 'patcher' && !isPcRom"\s+:rom="currentRom"\s+\/>/,
    );
  });

  it("rotates backgrounds in confirmed server order and cleans up its interval", () => {
    vi.useFakeTimers();
    const setBackground = vi.fn();
    const stop = scheduleBackgroundRotation(
      ["first", "second", "third"],
      "cover",
      true,
      setBackground,
    );

    expect(setBackground).toHaveBeenLastCalledWith("first");
    vi.advanceTimersByTime(10_000);
    expect(setBackground).toHaveBeenLastCalledWith("second");
    vi.advanceTimersByTime(10_000);
    expect(setBackground).toHaveBeenLastCalledWith("third");
    stop();
    vi.advanceTimersByTime(10_000);
    expect(setBackground).toHaveBeenCalledTimes(3);
  });

  it("serves selected owned backgrounds through the media content endpoint", () => {
    const source = readFileSync(
      "src/v2/components/GameDetails/useGameDetailsBackground.ts",
      "utf8",
    );

    expect(source).toContain("/api/roms/");
    expect(source).toContain(
      "/media/" + "$" + "{media.id}/content?v=" + "$" + "{rom.updated_at}",
    );
    expect(source).not.toContain(
      "FRONTEND_RESOURCES_PATH}" + "/" + "$" + "{media.owned_path}",
    );
  });

  it("restarts the rotation when the selected background list changes", () => {
    const source = readFileSync(
      "src/v2/components/GameDetails/useGameDetailsBackground.ts",
      "utf8",
    );

    expect(source).toContain("watch(");
    expect(source).toContain(
      "selectedBackgrounds,\n      fallback,\n      isActiveDetailsRoute,\n      reducedMotion,\n      heroVisible",
    );
    expect(source).toContain("{ immediate: true }");
  });

  it("passes selected local and active owned tracks to background audio as one collection", () => {
    const source = readFileSync(
      "src/v2/components/GameDetails/useGameDetailsBackground.ts",
      "utf8",
    );
    const mediaSource = readFileSync(
      "src/v2/composables/useGameDetailsMedia.ts",
      "utf8",
    );

    expect(source).toContain("selectedBackgroundAudio");
    expect(mediaSource).toContain('file.category === "soundtrack"');
    expect(mediaSource).toContain("owned_background_audio_media_ids");
    expect(mediaSource).toContain('media.role === "soundtrack"');
    expect(mediaSource).toContain('media.state === "active"');
    expect(mediaSource).toContain("/media/${media.id}/content");
    expect(source).toContain("backgroundAudio.playRandom(tracks)");
    expect(source).toContain("onCleanup(() => backgroundAudio.stop())");
  });

  it("combines local and active owned background candidates without source weighting", () => {
    const tracks = selectedBackgroundAudioTracks({
      id: 44,
      files: [
        { id: 1, category: "soundtrack", file_name: "local.mp3" },
        { id: 2, category: "game", file_name: "game.exe" },
      ],
      local_background_audio_file_ids: [1],
      owned_background_audio_media_ids: [10, 11],
      owned_media: [
        { id: 10, role: "soundtrack", state: "active" },
        { id: 11, role: "soundtrack", state: "tombstoned" },
      ],
    });

    expect(tracks).toEqual([
      {
        id: 1,
        url: "/api/roms/1/files/content/local.mp3",
      },
      {
        id: 10,
        url: "/api/roms/44/media/10/content",
      },
    ]);
  });

  it("keeps the selected background visible when motion is reduced", () => {
    const source = readFileSync("src/v2/styles/global.css", "utf8");

    expect(source).toContain("html.r-v2-reduced-motion .r-v2-bg__layer");
    expect(source).not.toContain("html.r-v2-reduced-motion .r-v2-bg,");
  });

  it("keeps the first background static when motion is reduced or a list is singular", () => {
    vi.useFakeTimers();
    const setBackground = vi.fn();
    const reducedStop = scheduleBackgroundRotation(
      ["first", "second"],
      "cover",
      false,
      setBackground,
    );
    vi.advanceTimersByTime(30_000);
    expect(setBackground).toHaveBeenCalledTimes(1);
    reducedStop();

    const singleStop = scheduleBackgroundRotation(
      ["first"],
      "cover",
      true,
      setBackground,
    );
    vi.advanceTimersByTime(30_000);
    expect(setBackground).toHaveBeenCalledTimes(2);
    singleStop();
  });
});

afterEach(() => vi.useRealTimers());
