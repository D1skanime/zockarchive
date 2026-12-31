import { onUnmounted } from "vue";
import api from "@/services/api";

export const storyPlatform = {
  id: 7,
  slug: "gb",
  fs_slug: "gb",
  selection_key: "gb",
  name: "Game Boy",
  display_name: "Game Boy",
  rom_count: 0,
  igdb_slug: null,
  moby_slug: null,
  hltb_slug: null,
  libretro_slug: null,
  created_at: "2026-01-01",
  updated_at: "2026-01-01",
  fs_size_bytes: 0,
  is_unidentified: false,
  is_identified: true,
  missing_from_fs: false,
  firmware_count: 0,
};

/** All story requests are answered locally, including unknown endpoints. */
export function useScanStoryApi(
  mode: "normal" | "empty" | "error" | "longMany" = "normal",
) {
  const previous = api.defaults.adapter;
  const platforms =
    mode === "longMany"
      ? Array.from({ length: 32 }, (_, index) => ({
          ...storyPlatform,
          id: index + 7,
          slug: `example-${index}`,
          fs_slug: `example-${index}`,
          selection_key: `example-${index}`,
          name: `Fictional platform ${index} ${"extended collection ".repeat(5)}`,
          display_name: `Fictional platform ${index} ${"extended collection ".repeat(5)}`,
        }))
      : mode === "empty"
        ? []
        : [storyPlatform];
  api.defaults.adapter = async (config) => {
    const url = config.url || "";
    let data: unknown = [];
    if (mode === "error" && url.includes("/browse"))
      throw new Error("Synthetic listing error");
    if (url.includes("/setup/folders/assignments"))
      data = {
        folders: platforms.map((platform) => ({
          disposition: "platform",
          mapping_id: platform.id,
          platform_slug: platform.slug,
        })),
      };
    else if (url.includes("/storage/roots/") && url.includes("/browse"))
      data = {
        entries: config.params?.parent
          ? []
          : [{ name: "Example", relative_path: "Example", navigable: true }],
        next_cursor: null,
      };
    else if (url.includes("/storage/roots"))
      data = [
        {
          id: 1,
          active: true,
          health: { reachable: true, readable: true, non_writable: true },
        },
      ];
    else if (url.includes("/storage/mappings/platforms/"))
      data = {
        id: 1,
        platform_id: 7,
        storage_root_id: 1,
        active: true,
        version: 1,
        relative_path: "",
      };
    else if (url.includes("/platforms")) data = platforms;
    else if (url.includes("/scan-folder-review/inventory"))
      data = {
        run_id: "a".repeat(64),
        generation: 1,
        mapping_id: 1,
        mapping_revision: 1,
        scope: "",
        selected_file: null,
        complete: true,
        entry_count: 1,
        status: "complete",
        expires_at: "2030-01-01",
        next_case: null,
        candidate_continuation: config.params?.work_cursor ? null : [1, 0],
        pending_reason: "",
        cases: [],
        candidates: Array.from({ length: 12 }, (_, index) => ({
          relative_path: `Example/Page-${config.params?.work_cursor || 0}/Game-${index}.gb`,
        })),
      };
    if (mode === "error" && url.includes("/storage/mappings"))
      throw new Error("Synthetic mapping error");
    return { data, status: 200, statusText: "OK", headers: {}, config };
  };
  onUnmounted(() => {
    api.defaults.adapter = previous;
  });
}
