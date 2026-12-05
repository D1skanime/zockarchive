import axios from "axios";
import { computed, ref } from "vue";
import { useI18n } from "vue-i18n";
import type {
  RomOwnedMediaSchema,
  RomOwnedMediaSurface,
} from "@/__generated__";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

export function useArtworkMedia({
  rom,
  refreshCanonical,
}: {
  rom: () => DetailedRom;
  refreshCanonical: () => Promise<void>;
}) {
  const { t } = useI18n();
  const snackbar = useSnackbar();
  const confirm = useConfirm();
  const refreshing = ref(false);
  const mutatingId = ref<number | null>(null);
  const uploading = ref(false);
  const uploadProgress = ref<Record<string, number>>({});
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
  function errorMessage(error: unknown) {
    if (axios.isAxiosError(error))
      return typeof error.response?.data?.detail === "string"
        ? error.response.data.detail
        : error.message;
    return error instanceof Error ? error.message : String(error);
  }
  async function recoverFromConflict(error: unknown) {
    if (axios.isAxiosError(error) && error.response?.status === 409) {
      await refreshCanonical();
      snackbar.warning(t("rom.owned-media-order-conflict"));
      return true;
    }
    return false;
  }
  async function togglePlacement(
    item: RomOwnedMediaSchema,
    surface: RomOwnedMediaSurface,
  ) {
    if (mutatingId.value !== null) return;
    mutatingId.value = item.id;
    try {
      if (hasPlacement(item, surface))
        await romApi.removeOwnedMediaPlacement({
          romId: rom().id,
          mediaId: item.id,
          surface,
          expectedVersion: rom().updated_at,
        });
      else
        await romApi.setOwnedMediaPlacement({
          romId: rom().id,
          mediaId: item.id,
          surface,
          expectedVersion: rom().updated_at,
        });
      await refreshCanonical();
    } catch (error) {
      if (!(await recoverFromConflict(error)))
        snackbar.error(errorMessage(error));
    } finally {
      mutatingId.value = null;
    }
  }
  async function refreshProviderArtwork() {
    if (refreshing.value) return;
    refreshing.value = true;
    try {
      await romApi.refreshOwnedMedia({
        romId: rom().id,
        expectedVersion: rom().updated_at,
      });
      await refreshCanonical();
      snackbar.success(t("common.refresh"));
    } catch (error) {
      if (!(await recoverFromConflict(error)))
        snackbar.error(errorMessage(error));
    } finally {
      refreshing.value = false;
    }
  }
  async function uploadArtwork(files: File[]) {
    if (uploading.value || files.length === 0) return;
    uploading.value = true;
    uploadProgress.value = Object.fromEntries(
      files.map((file) => [file.name, 0]),
    );
    const results = await Promise.allSettled(
      files.map((file) =>
        romApi.uploadOwnedMedia({
          romId: rom().id,
          role: "artwork",
          file,
          expectedVersion: rom().updated_at,
          onUploadProgress: (event) => {
            uploadProgress.value[file.name] = event.total
              ? Math.round((event.loaded / event.total) * 100)
              : 0;
          },
        }),
      ),
    );
    try {
      if (results.some((result) => result.status === "fulfilled")) {
        await refreshCanonical();
        snackbar.success(t("common.uploaded-n", results.length));
      }
      if (results.some((result) => result.status === "rejected"))
        snackbar.error(t("rom.owned-media-upload-failed"));
    } finally {
      uploading.value = false;
      uploadProgress.value = {};
    }
  }
  async function deleteArtwork(item: RomOwnedMediaSchema) {
    if (
      !(await confirm({
        title: t("rom.delete-artwork-title"),
        body: item.display_label,
        confirmText: t("common.delete"),
        tone: "danger",
      }))
    )
      return;
    mutatingId.value = item.id;
    try {
      await romApi.deleteOwnedMedia({
        romId: rom().id,
        mediaId: item.id,
        expectedVersion: rom().updated_at,
      });
      await refreshCanonical();
      snackbar.success(t("rom.owned-media-deleted"));
    } catch (error) {
      if (!(await recoverFromConflict(error)))
        snackbar.error(errorMessage(error));
    } finally {
      mutatingId.value = null;
    }
  }
  return {
    artworkUrls,
    deleteArtwork,
    errorMessage,
    hasPlacement,
    lightboxIndex,
    lightboxOpen,
    mediaContentUrl,
    mediaProvenance,
    mutatingId,
    ownedArtwork,
    recoverFromConflict,
    refreshProviderArtwork,
    refreshing,
    togglePlacement,
    uploadArtwork,
    uploadProgress,
    uploading,
  };
}
