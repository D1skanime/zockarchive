import { computed } from "vue";
import type { RomFileCategory } from "@/__generated__";

type Translate = (key: string) => string;

interface FolderMeta {
  label: string;
  icon: string;
}

export function useFilesTabBrowser(t: Translate) {
  const categoryMeta = computed<
    Record<RomFileCategory, { label: string; icon: string }>
  >(() => ({
    game: {
      label: t("rom.category-game"),
      icon: "mdi-gamepad-variant-outline",
    },
    dlc: { label: t("rom.category-dlc"), icon: "mdi-puzzle-outline" },
    update: { label: t("rom.category-update"), icon: "mdi-update" },
    patch: { label: t("rom.category-patch"), icon: "mdi-bandage" },
    mod: { label: t("rom.category-mod"), icon: "mdi-tools" },
    hack: { label: t("rom.category-hack"), icon: "mdi-pencil-ruler" },
    translation: {
      label: t("rom.category-translation"),
      icon: "mdi-translate",
    },
    demo: { label: t("rom.category-demo"), icon: "mdi-flask-outline" },
    prototype: { label: t("rom.category-prototype"), icon: "mdi-test-tube" },
    cheat: { label: t("rom.category-cheat"), icon: "mdi-incognito" },
    manual: {
      label: t("rom.manual"),
      icon: "mdi-book-open-page-variant-outline",
    },
    soundtrack: { label: t("rom.soundtrack"), icon: "mdi-music-note-outline" },
    screenshot: {
      label: t("rom.screenshots"),
      icon: "mdi-image-multiple-outline",
    },
  }));
  const folderMeta = computed<Record<string, FolderMeta>>(() => {
    const category = categoryMeta.value;
    return {
      game: category.game,
      games: category.game,
      dlc: category.dlc,
      dlcs: category.dlc,
      update: category.update,
      updates: category.update,
      patch: category.patch,
      patches: category.patch,
      mod: category.mod,
      mods: category.mod,
      hack: category.hack,
      hacks: category.hack,
      translation: category.translation,
      translations: category.translation,
      demo: category.demo,
      demos: category.demo,
      prototype: category.prototype,
      prototypes: category.prototype,
      cheat: category.cheat,
      cheats: category.cheat,
      manual: category.manual,
      manuals: category.manual,
      soundtrack: category.soundtrack,
      soundtracks: category.soundtrack,
      ost: category.soundtrack,
      osts: category.soundtrack,
      unassigned: {
        label: t("rom.download-group-unassigned"),
        icon: "mdi-file-question-outline",
      },
      screenshot: {
        label: t("rom.screenshots"),
        icon: "mdi-image-multiple-outline",
      },
      screenshots: {
        label: t("rom.screenshots"),
        icon: "mdi-image-multiple-outline",
      },
    };
  });
  return { folderMeta };
}
