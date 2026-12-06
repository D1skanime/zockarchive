import { computed } from "vue";
import { useI18n } from "vue-i18n";
import type { RomOwnedMediaSchema } from "@/__generated__";
import type { OwnedMediaMutationContext } from "@/v2/components/GameDetails/useOwnedMediaMutation";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

export function useLogoMedia({
  rom,
  mutation,
}: {
  rom: () => DetailedRom;
  mutation: OwnedMediaMutationContext;
}) {
  const { t } = useI18n();
  const activeLogoId = computed(() => rom().active_owned_logo_media_id ?? null);
  const ownedLogos = computed(() =>
    (rom().owned_media ?? []).filter(
      (item) => item.role === "logo" && item.state === "active",
    ),
  );

  async function uploadLogos(files: File[]) {
    await mutation.uploadMedia("logo", files);
  }
  async function selectLogo(item: RomOwnedMediaSchema) {
    await mutation.runMutation(item.id, () =>
      romApi.setActiveOwnedLogo({
        romId: rom().id,
        mediaId: item.id,
        expectedVersion: rom().updated_at,
      }),
    );
  }
  async function clearLogo() {
    if (activeLogoId.value === null) return;
    await mutation.runMutation(activeLogoId.value, () =>
      romApi.setActiveOwnedLogo({
        romId: rom().id,
        mediaId: null,
        expectedVersion: rom().updated_at,
      }),
    );
  }
  async function deleteLogo(item: RomOwnedMediaSchema) {
    await mutation.deleteMedia(item, t("rom.delete-logo-title"));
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
