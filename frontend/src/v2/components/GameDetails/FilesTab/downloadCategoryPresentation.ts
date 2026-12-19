import type { DownloadCategory } from "@/__generated__";

export type CategoryChoice = DownloadCategory | null;

const downloadCategoryGroupLabelKeys: Record<DownloadCategory, string> = {
  main_game: "rom.pc-base-game",
  updates_patches: "rom.pc-updates",
  dlcs: "rom.category-dlc",
  expansions: "rom.download-group-expansions",
  soundtrack: "rom.soundtrack",
  manual: "rom.manual",
  artbook_extras: "rom.download-group-artbook-extras",
  unassigned: "rom.download-group-unassigned",
};

export function downloadCategoryGroupLabel(
  category: DownloadCategory,
  t: (key: string) => string,
) {
  return t(downloadCategoryGroupLabelKeys[category]);
}

export function downloadCategoryOptions(t: (key: string) => string) {
  return [
    { title: t("rom.category-game"), value: "main_game" },
    { title: t("rom.category-update"), value: "updates_patches" },
    { title: t("rom.category-dlc"), value: "dlcs" },
    { title: t("rom.download-group-expansions"), value: "expansions" },
    { title: t("rom.soundtrack"), value: "soundtrack" },
    { title: t("rom.manual"), value: "manual" },
    { title: t("rom.download-group-artbook-extras"), value: "artbook_extras" },
    { title: t("rom.download-group-unassigned"), value: "unassigned" },
  ] satisfies { title: string; value: DownloadCategory }[];
}

export function downloadCategoryLabel(
  category: DownloadCategory | null | undefined,
  t: (key: string) => string,
) {
  if (category === null || category === undefined)
    return t("rom.download-category-reset");
  return (
    downloadCategoryOptions(t).find((item) => item.value === category)?.title ??
    category
  );
}
