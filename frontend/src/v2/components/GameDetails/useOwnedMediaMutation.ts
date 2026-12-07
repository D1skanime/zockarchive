import axios from "axios";
import { ref, type Ref } from "vue";
import { useI18n } from "vue-i18n";
import type { RomOwnedMediaRole, RomOwnedMediaSchema } from "@/__generated__";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

export interface OwnedMediaMutationContext {
  uploading: Ref<boolean>;
  uploadProgress: Ref<Record<string, number>>;
  mutatingId: Ref<number | null>;
  errorMessage: (error: unknown) => string;
  recoverFromConflict: (error: unknown) => Promise<boolean>;
  runMutation: (
    mediaId: number,
    action: () => Promise<unknown>,
    successMessage?: string,
  ) => Promise<void>;
  uploadMedia: (role: RomOwnedMediaRole, files: File[]) => Promise<void>;
  deleteMedia: (item: RomOwnedMediaSchema, title: string) => Promise<void>;
}

export function useOwnedMediaMutation({
  rom,
  refreshCanonical,
}: {
  rom: () => DetailedRom;
  refreshCanonical: () => Promise<void>;
}): OwnedMediaMutationContext {
  const { t } = useI18n();
  const snackbar = useSnackbar();
  const confirm = useConfirm();
  const mutatingId = ref<number | null>(null);
  const uploading = ref(false);
  const uploadProgress = ref<Record<string, number>>({});

  function errorMessage(error: unknown) {
    if (axios.isAxiosError(error)) {
      const detail = error.response?.data?.detail;
      const status = error.response?.status;
      const code =
        typeof detail === "object" && detail !== null
          ? (detail as { code?: unknown }).code
          : error.response?.data?.code;
      if (status === 413 || code === "media_too_large")
        return t("rom.owned-media-upload-too-large");
      if (code === "invalid_visual_media")
        return t("rom.owned-media-upload-failed");
      if (typeof detail === "object" && detail !== null) {
        const message = (detail as { message?: unknown }).message;
        if (typeof message === "string") return message;
      }
      return typeof detail === "string" ? detail : error.message;
    }
    return error instanceof Error ? error.message : String(error);
  }

  async function recoverFromConflict(error: unknown) {
    if (
      axios.isAxiosError(error) &&
      error.response?.status === 409 &&
      (error.response.data?.detail === "Media catalog changed" ||
        error.response.data?.detail?.code === "media_catalog_conflict")
    ) {
      await refreshCanonical();
      snackbar.warning(t("rom.owned-media-order-conflict"));
      return true;
    }
    return false;
  }

  async function runMutation(
    mediaId: number,
    action: () => Promise<unknown>,
    successMessage?: string,
  ) {
    if (mutatingId.value !== null) return;
    mutatingId.value = mediaId;
    try {
      await action();
      await refreshCanonical();
      if (successMessage) snackbar.success(successMessage);
    } catch (error) {
      if (!(await recoverFromConflict(error)))
        snackbar.error(errorMessage(error));
    } finally {
      mutatingId.value = null;
    }
  }

  async function uploadMedia(role: RomOwnedMediaRole, files: File[]) {
    if (uploading.value || files.length === 0) return;
    uploading.value = true;
    uploadProgress.value = Object.fromEntries(
      files.map((file) => [file.name, 0]),
    );
    let expectedVersion = rom().updated_at;
    let uploadedCount = 0;
    let uploadFailure: string | null = null;
    try {
      for (const file of files) {
        try {
          const { data: updatedRom } = await romApi.uploadOwnedMedia({
            romId: rom().id,
            role,
            file,
            expectedVersion,
            onUploadProgress: (event) => {
              uploadProgress.value[file.name] = event.total
                ? Math.round((event.loaded / event.total) * 100)
                : 0;
            },
          });
          expectedVersion = updatedRom.updated_at;
          uploadedCount += 1;
        } catch (error) {
          if (await recoverFromConflict(error)) break;
          uploadFailure ??= errorMessage(error);
        }
      }
      if (uploadedCount > 0) {
        await refreshCanonical();
        snackbar.success(t("common.uploaded-n", uploadedCount));
      }
      if (uploadFailure) snackbar.error(uploadFailure);
    } finally {
      uploading.value = false;
      uploadProgress.value = {};
    }
  }

  async function deleteMedia(item: RomOwnedMediaSchema, title: string) {
    if (
      !(await confirm({
        title,
        body: item.display_label,
        confirmText: t("common.delete"),
        tone: "danger",
      }))
    )
      return;
    await runMutation(
      item.id,
      () =>
        romApi.deleteOwnedMedia({
          romId: rom().id,
          mediaId: item.id,
          expectedVersion: rom().updated_at,
        }),
      t("rom.owned-media-deleted"),
    );
  }

  return {
    uploading,
    uploadProgress,
    mutatingId,
    errorMessage,
    recoverFromConflict,
    runMutation,
    uploadMedia,
    deleteMedia,
  };
}
