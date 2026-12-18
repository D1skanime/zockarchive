import type {
  DetailedRomSchema,
  PcMetadataCandidatesResponse,
  PcMetadataSelectionRequest,
  PcMetadataSelectionResponse,
  PcComponentMetadataSelectionResponse,
  PcLocalMediaCandidatesResponse,
  PcLocalMediaSelectionRequest,
  PcLocalMediaSelectionResponse,
} from "@/__generated__";
import api from "@/services/api";
import { normalizePcMatcherCandidates } from "./rom-library";

type DetailedRom = DetailedRomSchema;

export async function getPcMetadataCandidates({ romId }: { romId: number }) {
  return api.get<PcMetadataCandidatesResponse>(
    `/roms/${romId}/pc-metadata-candidates`,
  );
}

export async function searchPcMetadataCandidates({
  romId,
  query,
  metadataLocale,
}: {
  romId: number;
  query: string;
  metadataLocale?: string;
}) {
  const response = await api.get<PcMetadataCandidatesResponse>(
    `/roms/${romId}/pc-metadata-candidates`,
    { params: { query, metadata_locale: metadataLocale } },
  );
  return normalizePcMatcherCandidates(response.data);
}

export async function selectPcMetadataCandidate({
  romId,
  selection,
}: {
  romId: number;
  selection: PcMetadataSelectionRequest;
}) {
  return api.post<PcMetadataSelectionResponse>(
    `/roms/${romId}/pc-metadata-selection`,
    selection,
  );
}

export async function getPcComponentMetadataCandidates({
  romId,
  componentId,
}: {
  romId: number;
  componentId: number;
}) {
  return api.get<PcMetadataCandidatesResponse>(
    `/roms/${romId}/pc-components/${componentId}/metadata-candidates`,
  );
}

export async function searchPcComponentMetadataCandidates({
  romId,
  componentId,
  query,
  metadataLocale,
}: {
  romId: number;
  componentId: number;
  query: string;
  metadataLocale?: string;
}) {
  const response = await api.get<PcMetadataCandidatesResponse>(
    `/roms/${romId}/pc-components/${componentId}/metadata-candidates`,
    { params: { query, metadata_locale: metadataLocale } },
  );
  return normalizePcMatcherCandidates(response.data);
}

export async function selectPcComponentMetadataCandidate({
  romId,
  componentId,
  selection,
}: {
  romId: number;
  componentId: number;
  selection: PcMetadataSelectionRequest;
}) {
  return api.post<PcComponentMetadataSelectionResponse>(
    `/roms/${romId}/pc-components/${componentId}/metadata-selection`,
    selection,
  );
}

export async function getPcLocalMediaCandidates({ romId }: { romId: number }) {
  return api.get<PcLocalMediaCandidatesResponse>(
    `/roms/${romId}/pc-local-media-candidates`,
  );
}

export async function selectPcLocalMedia({
  romId,
  selection,
}: {
  romId: number;
  selection: PcLocalMediaSelectionRequest;
}) {
  return api.post<PcLocalMediaSelectionResponse>(
    `/roms/${romId}/pc-local-media-selection`,
    selection,
  );
}

export async function getRomByMetadataProvider({
  field,
  id,
}: {
  field: Partial<keyof DetailedRom>;
  id: number;
}) {
  return api.get<DetailedRom>(`/roms/by-metadata-provider/`, {
    params: { [field]: id },
  });
}
