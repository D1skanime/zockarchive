import { computed, type Ref } from "vue";
import { useI18n } from "vue-i18n";
import type { RomOwnedMediaSchema } from "@/__generated__";
import { useConfirm } from "@/v2/composables/useConfirm";
import { useSnackbar } from "@/v2/composables/useSnackbar";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

export function useLogoMedia({
  rom,
  uploading,
  uploadProgress,
  mutatingId,
  refreshCanonical,
  recoverFromConflict,
  errorMessage,
}: {
  rom: () => DetailedRom;
  uploading: Ref<boolean>;
  uploadProgress: Ref<Record<string, number>>;
  mutatingId: Ref<number | null>;
  refreshCanonical: () => Promise<void>;
  recoverFromConflict: (error: unknown) => Promise<boolean>;
  errorMessage: (error: unknown) => string;
}) {
  const { t } = useI18n();
  const snackbar = useSnackbar();
  const confirm = useConfirm();
  const activeLogoId = computed(() => rom().active_owned_logo_media_id ?? null);
  const ownedLogos = computed(() =>
    (rom().owned_media ?? []).filter(
      (item) => item.role === "logo" && item.state === "active",
    ),
  );

  async function uploadLogos(files: File[]) {
    if (uploading.value || files.length === 0) return;
    uploading.value = true;
    uploadProgress.value = Object.fromEntries(
      files.map((file) => [file.name, 0]),
    );
    let expectedVersion = rom().updated_at;
    let uploadedCount = 0;
    let failed = false;
    try {
      for (const file of files) {
        try {
          const { data: updatedRom } = await romApi.uploadOwnedMedia({
            romId: rom().id,
            role: "logo",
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
          failed = true;
        }
      }
      if (uploadedCount > 0) {
        await refreshCanonical();
        snackbar.success(t("common.uploaded-n", uploadedCount));
      }
      if (failed) snackbar.error(t("rom.owned-media-upload-failed"));
    } finally {
      uploading.value = false;
      uploadProgress.value = {};
    }
  }
  async function selectLogo(item: RomOwnedMediaSchema) {
    if (mutatingId.value !== null) return;
    mutatingId.value = item.id;
    try {
      await romApi.setActiveOwnedLogo({
        romId: rom().id,
        mediaId: item.id,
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
  async function clearLogo() {
    if (mutatingId.value !== null || activeLogoId.value === null) return;
    mutatingId.value = activeLogoId.value;
    try {
      await romApi.setActiveOwnedLogo({
        romId: rom().id,
        mediaId: null,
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
  async function deleteLogo(item: RomOwnedMediaSchema) {
    if (
      !(await confirm({
        title: t("rom.delete-logo-title"),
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
    activeLogoId,
    ownedLogos,
    uploadLogos,
    selectLogo,
    clearLogo,
    deleteLogo,
  };
}
