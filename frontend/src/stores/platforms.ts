import { uniqBy } from "lodash";
import { defineStore } from "pinia";
import type { PlatformSchema, ScannablePlatformSchema } from "@/__generated__";
import api from "@/services/api";
import platformApi from "@/services/api/platform";

export type Platform = PlatformSchema;

let platformsFetchPromise: Promise<Platform[]> | null = null;
let scannablePlatformsFetchPromise: Promise<ScannablePlatformSchema[]> | null =
  null;
let scannablePlatformsFetchSequence = 0;

export default defineStore("platforms", {
  state: () => ({
    allPlatforms: [] as Platform[],
    scannerPlatforms: [] as ScannablePlatformSchema[],
    filesystemPlatforms: [] as Platform[],
    filterText: "" as string,
    fetchingPlatforms: false as boolean,
    fetchingScannablePlatforms: false as boolean,
  }),

  getters: {
    totalGames: ({ allPlatforms: value }) =>
      value.reduce((count, p) => count + p.rom_count, 0),
    filledPlatforms: ({ allPlatforms: all }) =>
      all
        .filter((p) => p.rom_count > 0)
        .sort((a, b) => a.display_name.localeCompare(b.display_name)),
    filteredPlatforms: ({ allPlatforms: all, filterText }) =>
      all
        .filter(
          (p) =>
            p.rom_count > 0 &&
            p.display_name.toLowerCase().includes(filterText.toLowerCase()),
        )
        .sort((a, b) => a.display_name.localeCompare(b.display_name)),
    // Scanner choices use the server's mapping-aware projection. Filesystem
    // rows extend it only when they do not have a catalog counterpart yet.
    scannablePlatforms: ({
      allPlatforms: all,
      scannerPlatforms: scanner,
      filesystemPlatforms: filesystem,
    }) => {
      const catalogSelectionKeys = new Set(
        all.map((platform) => platform.selection_key),
      );
      return uniqBy(
        [
          ...scanner,
          ...filesystem.filter(
            (platform) => !catalogSelectionKeys.has(platform.selection_key),
          ),
        ],
        "selection_key",
      ).sort((a, b) => a.display_name.localeCompare(b.display_name));
    },
  },

  actions: {
    _reorder() {
      this.allPlatforms = uniqBy(this.allPlatforms, "id").sort((a, b) => {
        return a.display_name.localeCompare(b.display_name);
      });
    },
    fetchPlatforms(): Promise<Platform[]> {
      if (platformsFetchPromise) return platformsFetchPromise;
      this.fetchingPlatforms = true;
      platformsFetchPromise = platformApi
        .getPlatforms()
        .then(({ data: platforms }) => {
          this.allPlatforms = platforms;
          return platforms;
        })
        .catch((error) => {
          console.error(error);
          throw error;
        })
        .finally(() => {
          this.fetchingPlatforms = false;
          platformsFetchPromise = null;
        });
      return platformsFetchPromise;
    },
    invalidateScannablePlatforms() {
      scannablePlatformsFetchSequence += 1;
      scannablePlatformsFetchPromise = null;
      this.fetchingScannablePlatforms = false;
      this.scannerPlatforms = [];
    },
    fetchScannablePlatforms(
      forceRefresh = false,
    ): Promise<ScannablePlatformSchema[]> {
      if (!forceRefresh && scannablePlatformsFetchPromise)
        return scannablePlatformsFetchPromise;

      const requestSequence = ++scannablePlatformsFetchSequence;
      this.fetchingScannablePlatforms = true;
      const request = api
        .get<ScannablePlatformSchema[]>("/platforms/scannable")
        .then(({ data: platforms }) => {
          if (requestSequence === scannablePlatformsFetchSequence) {
            this.scannerPlatforms = platforms;
          }
          return platforms;
        })
        .catch((error) => {
          console.error(error);
          throw error;
        })
        .finally(() => {
          if (requestSequence === scannablePlatformsFetchSequence) {
            this.fetchingScannablePlatforms = false;
            scannablePlatformsFetchPromise = null;
          }
        });
      scannablePlatformsFetchPromise = request;
      return request;
    },
    refreshScannablePlatforms(): Promise<ScannablePlatformSchema[]> {
      this.invalidateScannablePlatforms();
      return this.fetchScannablePlatforms(true);
    },
    fetchFilesystemPlatforms(): Promise<Platform[]> {
      return new Promise((resolve, reject) => {
        platformApi
          .getFilesystemPlatforms()
          .then(({ data: platforms }) => {
            this.filesystemPlatforms = platforms;
            resolve(platforms);
          })
          .catch((error) => {
            console.error(error);
            reject(error);
          });
      });
    },
    set(platforms: Platform[]) {
      this.allPlatforms = platforms;
    },
    add(platform: Platform) {
      this.allPlatforms.push(platform);
      this._reorder();
    },
    update(platform: Platform) {
      const index = this.allPlatforms.findIndex((p) => p.id === platform.id);
      this.allPlatforms[index] = platform;
      this._reorder();
    },
    has(id: number) {
      return this.allPlatforms.some((p) => p.id == id);
    },
    remove(platform: Platform) {
      this.allPlatforms = this.allPlatforms.filter((p) => {
        return p.slug !== platform.slug;
      });
    },
    get(platformId: number) {
      return this.allPlatforms.find((p) => p.id === platformId);
    },
    reset() {
      this.allPlatforms = [] as Platform[];
      this.invalidateScannablePlatforms();
      this.filesystemPlatforms = [] as Platform[];
      this.filterText = "";
    },
  },
});
