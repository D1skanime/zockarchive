import type { AxiosProgressEvent } from "axios";
import type {
  DetailedRomSchema,
  ManualDescriptionRequest,
  ManualDescriptionResponse,
  RomOwnedMediaPlacementMutationRequest,
  RomOwnedMediaReorderRequest,
  RomOwnedMediaRole,
  RomOwnedMediaSchema,
  RomOwnedMediaSurface,
} from "@/__generated__";
import type { RomLocalBackgroundAudioRequest } from "@/__generated__/models/RomLocalBackgroundAudioRequest";
import type { RomOwnedBackgroundAudioRequest } from "@/__generated__/models/RomOwnedBackgroundAudioRequest";
import api from "@/services/api";

type DetailedRom = DetailedRomSchema;
export async function getOwnedMedia({ romId }: { romId: number }) {
  return api.get<RomOwnedMediaSchema[]>(`/roms/${romId}/media`);
}
export async function setOwnedMediaPlacement({
  romId,
  mediaId,
  surface,
  expectedVersion,
}: {
  romId: number;
  mediaId: number;
  surface: RomOwnedMediaSurface;
  expectedVersion: string;
}) {
  const payload: RomOwnedMediaPlacementMutationRequest = {
    media_id: mediaId,
    surface,
    expected_version: expectedVersion,
  };
  return api.post<DetailedRom>(`/roms/${romId}/media/placements`, payload);
}

export async function removeOwnedMediaPlacement({
  romId,
  mediaId,
  surface,
  expectedVersion,
}: {
  romId: number;
  mediaId: number;
  surface: RomOwnedMediaSurface;
  expectedVersion: string;
}) {
  return api.delete<DetailedRom>(`/roms/${romId}/media/placements/${mediaId}`, {
    params: { surface, expected_version: expectedVersion },
  });
}

export async function replaceOwnedMediaPlacements({
  romId,
  surface,
  mediaIds,
  expectedVersion,
}: {
  romId: number;
  surface: RomOwnedMediaSurface;
  mediaIds: number[];
  expectedVersion: string;
}) {
  const payload: RomOwnedMediaReorderRequest = {
    surface,
    media_ids: mediaIds,
    expected_version: expectedVersion,
  };
  return api.put<DetailedRom>(`/roms/${romId}/media/placements`, payload);
}

export async function replaceLocalBackgroundAudio({
  romId,
  fileIds,
  expectedVersion,
}: {
  romId: number;
  fileIds: number[];
  expectedVersion: string;
}) {
  const payload: RomLocalBackgroundAudioRequest = {
    file_ids: fileIds,
    expected_version: expectedVersion,
  };
  return api.put<DetailedRom>(
    `/roms/${romId}/media/local-background-audio`,
    payload,
  );
}

export async function replaceOwnedBackgroundAudio({
  romId,
  mediaIds,
  expectedVersion,
}: {
  romId: number;
  mediaIds: number[];
  expectedVersion: string;
}) {
  const payload: RomOwnedBackgroundAudioRequest = {
    media_ids: mediaIds,
    expected_version: expectedVersion,
  };
  return api.put<DetailedRom>(
    `/roms/${romId}/media/owned-background-audio`,
    payload,
  );
}

export async function uploadOwnedMedia({
  romId,
  role,
  file,
  expectedVersion,
  onUploadProgress,
}: {
  romId: number;
  role: RomOwnedMediaRole;
  file: File;
  expectedVersion: string;
  onUploadProgress?: (progressEvent: AxiosProgressEvent) => void;
}) {
  const formData = new FormData();
  formData.append("role", role);
  formData.append("expected_version", expectedVersion);
  formData.append("media", file, file.name);
  return api.post<DetailedRom>(`/roms/${romId}/media/upload`, formData, {
    onUploadProgress,
  });
}

export async function deleteOwnedMedia({
  romId,
  mediaId,
  expectedVersion,
}: {
  romId: number;
  mediaId: number;
  expectedVersion: string;
}) {
  return api.delete<DetailedRom>(`/roms/${romId}/media/${mediaId}`, {
    params: { expected_version: expectedVersion },
  });
}

export async function updateManualDescription({
  romId,
  payload,
}: {
  romId: number;
  payload: ManualDescriptionRequest;
}) {
  return api.put<ManualDescriptionResponse>(
    `/roms/${romId}/description`,
    payload,
  );
}

export async function updatePcComponentManualDescription({
  romId,
  componentId,
  payload,
}: {
  romId: number;
  componentId: number;
  payload: ManualDescriptionRequest;
}) {
  return api.put<ManualDescriptionResponse>(
    `/roms/${romId}/pc-components/${componentId}/description`,
    payload,
  );
}
