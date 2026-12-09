import { computed } from "vue";
import { useI18n } from "vue-i18n";
import type { RomOwnedMediaSchema } from "@/__generated__";
import type { OwnedMediaMutationContext } from "@/v2/components/GameDetails/useOwnedMediaMutation";
import romApi from "@/v2/data/adapters/legacy/services/api/rom";
import type { DetailedRom } from "@/v2/data/adapters/legacy/stores/roms";

/** Owns Hero-specific selection while the shared mutation context owns storage changes. */
export function useHeroMedia({
  rom,
  mutation,
}: {
  rom: () => DetailedRom;
  mutation: OwnedMediaMutationContext;
}) {
  const { t } = useI18n();
  const activeHeroId = computed(() => rom().active_owned_hero_media_id ?? null);
  const ownedHeroes = computed(() =>
    (rom().owned_media ?? []).filter(
      (item) => item.role === "hero" && item.state === "active",
    ),
  );
  const heroUrls = computed(() =>
    ownedHeroes.value.map(
      (item) => `/api/roms/${rom().id}/media/${item.id}/content`,
    ),
  );
  const provenance = (item: RomOwnedMediaSchema) => {
    if (item.origin === "upload") return t("rom.owned-media-provenance-upload");
    if (item.provider)
      return t("rom.owned-media-provenance-provider", {
        provider: item.provider,
      });
    return t("rom.owned-media-provenance-unavailable");
  };
  const selectHero = (item: RomOwnedMediaSchema) =>
    mutation.runMutation(item.id, () =>
      romApi.setActiveOwnedHero({
        romId: rom().id,
        mediaId: item.id,
        expectedVersion: rom().updated_at,
      }),
    );
  const clearHero = () => {
    if (activeHeroId.value === null) return;
    return mutation.runMutation(activeHeroId.value, () =>
      romApi.setActiveOwnedHero({
        romId: rom().id,
        mediaId: null,
        expectedVersion: rom().updated_at,
      }),
    );
  };
  const saveFocus = (mediaId: number, focusX: number, focusY: number) =>
    mutation.runMutation(mediaId, () =>
      romApi.setOwnedHeroFocus({
        romId: rom().id,
        mediaId,
        focusX,
        focusY,
        expectedVersion: rom().updated_at,
      }),
    );
  const resetFocus = (mediaId: number) =>
    mutation.runMutation(mediaId, () =>
      romApi.setOwnedHeroFocus({
        romId: rom().id,
        mediaId,
        focusX: null,
        focusY: null,
        expectedVersion: rom().updated_at,
      }),
    );
  return {
    activeHeroId,
    clearHero,
    heroUrls,
    ownedHeroes,
    provenance,
    resetFocus,
    saveFocus,
    selectHero,
  };
}
