import type {
  DetailedRomSchema,
  OwnedHeroSelectionRequest,
  OwnedLogoSelectionRequest,
} from "@/__generated__";
import api from "@/services/api";
import legacyRomApi from "@/services/api/rom";

export * from "@/services/api/rom";

async function setActiveOwnedLogo({
  romId,
  mediaId,
  expectedVersion,
}: {
  romId: number;
  mediaId: number | null;
  expectedVersion: string;
}) {
  const payload: OwnedLogoSelectionRequest = {
    media_id: mediaId,
    expected_version: expectedVersion,
  };
  return api.put<DetailedRomSchema>(`/roms/${romId}/media/logo`, payload);
}

async function setActiveOwnedHero({
  romId,
  mediaId,
  expectedVersion,
}: {
  romId: number;
  mediaId: number | null;
  expectedVersion: string;
}) {
  const payload: OwnedHeroSelectionRequest = {
    media_id: mediaId,
    expected_version: expectedVersion,
  };
  return api.put<DetailedRomSchema>(`/roms/${romId}/media/hero`, payload);
}

export default { ...legacyRomApi, setActiveOwnedHero, setActiveOwnedLogo };
