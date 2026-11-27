import type { Ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { ROUTES } from "@/plugins/router";
import { removeRomsFromCatalog } from "@/services/api/catalogRemoval";
import type { Events } from "@/types/emitter";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import storeRoms, {
  type SimpleRom,
} from "@/v2/data/adapters/legacy/stores/roms";
import storeGalleryRoms from "@/v2/stores/galleryRoms";
import storeGallerySelection from "@/v2/stores/gallerySelection";

export function useCatalogRemovalDialog({
  roms,
  platformId,
  excludeOnDelete,
  closeDialog,
  emit,
  translate,
}: {
  roms: Ref<SimpleRom[]>;
  platformId: Ref<number>;
  excludeOnDelete: Ref<boolean>;
  closeDialog: () => void;
  emit: <Key extends keyof Events>(type: Key, event: Events[Key]) => void;
  translate: (key: string, values?: Record<string, number>) => string;
}) {
  const route = useRoute();
  const router = useRouter();
  const romsStore = storeRoms();
  const galleryRomsStore = storeGalleryRoms();
  const gallerySelectionStore = storeGallerySelection();
  const snackbar = useSnackbar();

  async function removeCatalogEntries() {
    const targetRoms = roms.value;
    const targetPlatformId = platformId.value;
    const exclude = excludeOnDelete.value;

    try {
      const response = await removeRomsFromCatalog({
        romIds: targetRoms.map((rom) => rom.id),
        excludeFromFutureScans: exclude,
      });
      const committedIds = new Set(
        response.data.items
          .filter((item) => !exclude || item.exact_exclusion_committed)
          .map((item) => item.rom_id),
      );
      const deletedRoms = targetRoms.filter((rom) => committedIds.has(rom.id));

      gallerySelectionStore.removeIds(deletedRoms.map((rom) => rom.id));
      romsStore.remove(deletedRoms);
      galleryRomsStore.remove(deletedRoms);
      romsStore.setRecentRoms(
        romsStore.recentRoms.filter(
          (rom) => !deletedRoms.some((deleted) => deleted.id === rom.id),
        ),
      );
      romsStore.setContinuePlayingRoms(
        romsStore.continuePlayingRoms.filter(
          (rom) => !deletedRoms.some((deleted) => deleted.id === rom.id),
        ),
      );
      emit("refreshDrawer", null);

      if (
        response.data.failed_ids.length > 0 ||
        committedIds.size !== targetRoms.length
      ) {
        roms.value = targetRoms.filter((rom) => !committedIds.has(rom.id));
        snackbar.error(translate("rom.delete-roms-failed"), {
          icon: "mdi-close-circle",
        });
        return;
      }

      snackbar.success(
        translate("rom.removed-from-catalog", {
          count: response.data.successful_items,
        }),
        { icon: "mdi-check-bold" },
      );
      closeDialog();
      if (route.name === "rom" && deletedRoms.length > 0) {
        router.push({
          name: ROUTES.PLATFORM,
          params: { platform: targetPlatformId },
        });
      }
    } catch (error: unknown) {
      console.error(error);
      const axiosErr = error as { response?: { data?: { detail?: string } } };
      snackbar.error(
        axiosErr.response?.data?.detail ?? translate("rom.delete-roms-failed"),
        { icon: "mdi-close-circle" },
      );
    }
  }

  return { removeCatalogEntries };
}
