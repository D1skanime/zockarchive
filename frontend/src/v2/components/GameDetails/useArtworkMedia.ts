import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import type {
  RomOwnedMediaSchema,
  RomOwnedMediaSurface,
} from "@/__generated__";
import { useOwnedMediaMutation } from "@/v2/components/GameDetails/useOwnedMediaMutation";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";
import { providerMediaOutcomeMessageFromResponse } from "@/v2/utils/providerMediaOutcomes";

export function useArtworkMedia({
  rom,
  refreshCanonical,
}: {
  rom: () => DetailedRom;
  refreshCanonical: () => Promise<void>;
}) {
  const { t } = useI18n();
  const snackbar = useSnackbar();
  const refreshing = ref(false);
  const mutation = useOwnedMediaMutation({ rom, refreshCanonical });
  const lightboxIndex = ref(0);
  const lightboxOpen = ref(false);
  const ownedArtwork = computed(() =>
    (rom().owned_media ?? []).filter(
      (item) => item.role === "artwork" && item.state === "active",
    ),
  );
  const artworkUrls = computed(() =>
    ownedArtwork.value.map((item) => mediaContentUrl(item.id)),
  );

  function mediaContentUrl(mediaId: number) {
    return `/api/roms/${rom().id}/media/${mediaId}/content`;
  }
  function mediaProvenance(item: RomOwnedMediaSchema) {
    if (item.origin === "upload") return t("rom.owned-media-provenance-upload");
    if (item.provider)
      return t("rom.owned-media-provenance-provider", {
        provider: item.provider,
      });
    return t("rom.owned-media-provenance-unavailable");
  }
  function hasPlacement(
    item: RomOwnedMediaSchema,
    surface: RomOwnedMediaSurface,
  ) {
    return (
      item.placements?.some((placement) => placement.surface === surface) ??
      false
    );
  }
  async function togglePlacement(
    item: RomOwnedMediaSchema,
    surface: RomOwnedMediaSurface,
  ) {
    await mutation.runMutation(item.id, () =>
      hasPlacement(item, surface)
        ? romApi.removeOwnedMediaPlacement({
            romId: rom().id,
            mediaId: item.id,
            surface,
            expectedVersion: rom().updated_at,
          })
        : romApi.setOwnedMediaPlacement({
            romId: rom().id,
            mediaId: item.id,
            surface,
            expectedVersion: rom().updated_at,
          }),
    );
  }
  async function refreshProviderArtwork() {
    if (refreshing.value) return;
    refreshing.value = true;
    try {
      const response = await romApi.refreshOwnedMedia({
        romId: rom().id,
        expectedVersion: rom().updated_at,
      });
      await refreshCanonical();
      snackbar.success(
        providerMediaOutcomeMessageFromResponse(response, t) ??
          t("common.refresh"),
      );
    } catch (error) {
      if (!(await mutation.recoverFromConflict(error)))
        snackbar.error(mutation.errorMessage(error));
    } finally {
      refreshing.value = false;
    }
  }
  async function uploadArtwork(files: File[]) {
    await mutation.uploadMedia("artwork", files);
  }
  async function deleteArtwork(item: RomOwnedMediaSchema) {
    await mutation.deleteMedia(item, t("rom.delete-artwork-title"));
  }
  return {
    artworkUrls,
    deleteArtwork,
    errorMessage: mutation.errorMessage,
    hasPlacement,
    lightboxIndex,
    lightboxOpen,
    mediaContentUrl,
    mediaProvenance,
    mutatingId: mutation.mutatingId,
    ownedArtwork,
    recoverFromConflict: mutation.recoverFromConflict,
    refreshProviderArtwork,
    refreshing,
    togglePlacement,
    uploadArtwork,
    uploadProgress: mutation.uploadProgress,
    uploading: mutation.uploading,
  };
}
