import type { AxiosProgressEvent } from "axios";
import type {
  Body_update_rom_api_roms__id__put as UpdateRomInput,
  DetailedRomSchema,
  DownloadCategory,
  ManualMetadata,
  RomUserData,
  RomUserSchema,
  SimpleRomSchema,
  SoundtrackTrackMetaSchema,
  UserNoteSchema,
  RomFiltersDict,
} from "@/__generated__";
import api from "@/services/api";
import storeUpload from "@/stores/upload";
import { buildFormInput, type FormInputField } from "@/utils/formData";

type DetailedRom = DetailedRomSchema;
type SimpleRom = SimpleRomSchema;
export type UpdateRom = SimpleRom & {
  artwork?: File;
  manual_metadata?: ManualMetadata | null;
  raw_metadata?: {
    igdb_metadata?: string;
    moby_metadata?: string;
    ss_metadata?: string;
    launchbox_metadata?: string;
    hasheous_metadata?: string;
    flashpoint_metadata?: string;
    hltb_metadata?: string;
  };
};

export async function updateRom({
  rom,
  removeCover = false,
  unmatch = false,
  metadataLocale,
  expectedVersion,
}: {
  rom: Omit<UpdateRom, "fs_name">;
  removeCover?: boolean;
  unmatch?: boolean;
  metadataLocale?: string;
  expectedVersion?: string;
}) {
  const toFormIdValue = (value: number | string | null | undefined): string =>
    value === null || value === undefined ? "" : String(value);

  const fields: FormInputField<UpdateRomInput>[] = [
    ["name", rom.name],
    ["name_sort_key", rom.name_sort_key ?? ""],
    ["summary", rom.summary],
    ["igdb_id", toFormIdValue(rom.igdb_id)],
    ["steam_id", toFormIdValue(rom.steam_id)],
    ["sgdb_id", toFormIdValue(rom.sgdb_id)],
    ["moby_id", toFormIdValue(rom.moby_id)],
    ["ss_id", toFormIdValue(rom.ss_id)],
    ["launchbox_id", toFormIdValue(rom.launchbox_id)],
    ["ra_id", toFormIdValue(rom.ra_id)],
    ["flashpoint_id", toFormIdValue(rom.flashpoint_id)],
    ["hasheous_id", toFormIdValue(rom.hasheous_id)],
    ["tgdb_id", toFormIdValue(rom.tgdb_id)],
    ["hltb_id", toFormIdValue(rom.hltb_id)],
    ["libretro_id", toFormIdValue(rom.libretro_id)],
  ];

  if (rom.manual_metadata) {
    fields.push(["raw_manual_metadata", JSON.stringify(rom.manual_metadata)]);
  }

  if (rom.raw_metadata?.igdb_metadata) {
    fields.push(["raw_igdb_metadata", rom.raw_metadata.igdb_metadata]);
  }
  if (rom.raw_metadata?.moby_metadata) {
    fields.push(["raw_moby_metadata", rom.raw_metadata.moby_metadata]);
  }
  if (rom.raw_metadata?.ss_metadata) {
    fields.push(["raw_ss_metadata", rom.raw_metadata.ss_metadata]);
  }
  if (rom.raw_metadata?.launchbox_metadata) {
    fields.push([
      "raw_launchbox_metadata",
      rom.raw_metadata.launchbox_metadata,
    ]);
  }
  if (rom.raw_metadata?.hasheous_metadata) {
    fields.push(["raw_hasheous_metadata", rom.raw_metadata.hasheous_metadata]);
  }
  if (rom.raw_metadata?.flashpoint_metadata) {
    fields.push([
      "raw_flashpoint_metadata",
      rom.raw_metadata.flashpoint_metadata,
    ]);
  }
  if (rom.raw_metadata?.hltb_metadata) {
    fields.push(["raw_hltb_metadata", rom.raw_metadata.hltb_metadata]);
  }

  // Don't set url_cover on manual artwork upload
  if (rom.artwork) {
    fields.push(["artwork", rom.artwork]);
  } else {
    fields.push(["url_cover", rom.url_cover]);
  }
  const formData = buildFormInput<UpdateRomInput>(fields);

  return api.put<DetailedRom>(`/roms/${rom.id}`, formData, {
    params: {
      remove_cover: removeCover,
      unmatch_metadata: unmatch,
      metadata_locale: metadataLocale,
      expected_version: expectedVersion,
    },
  });
}

export function uploadManual({ romId, file }: { romId: number; file: File }) {
  const uploadStore = storeUpload();
  const operationId = `primary-manual:${romId}`;
  const formData = new FormData();
  formData.append(file.name, file);

  uploadStore.startOperation(operationId, file.name);
  return api
    .post(`/roms/${romId}/manuals`, formData, {
      headers: {
        "Content-Type": "multipart/form-data",
        "X-Upload-Filename": file.name,
      },
      params: {},
      onUploadProgress: (progressEvent: AxiosProgressEvent) => {
        uploadStore.updateOperation(operationId, progressEvent);
      },
    })
    .catch((error) => {
      uploadStore.failOperation(operationId, error.response?.data?.detail);
      throw error;
    });
}

export async function uploadManuals({
  romId,
  filesToUpload,
}: {
  romId: number;
  filesToUpload: File[];
}) {
  const uploadStore = storeUpload();

  const promises = filesToUpload.map((file) => {
    const formData = new FormData();
    formData.append(file.name, file);

    uploadStore.start(file.name);
    return new Promise((resolve, reject) => {
      api
        .post(`/roms/${romId}/manuals`, formData, {
          headers: {
            "Content-Type": "multipart/form-data",
            "X-Upload-Filename": file.name,
          },
          params: {},
          onUploadProgress: (progressEvent: AxiosProgressEvent) => {
            uploadStore.update(file.name, progressEvent);
          },
        })
        .then(resolve)
        .catch((error) => {
          uploadStore.fail(file.name, error.response?.data?.detail);
          reject(error);
        });
    });
  });

  return Promise.allSettled(promises);
}

export async function removeManual({ romId }: { romId: number }) {
  return api.delete<DetailedRom>(`/roms/${romId}/manuals`);
}

export async function redownloadManual({ romId }: { romId: number }) {
  return api.post(`/roms/${romId}/manuals/redownload`);
}

export async function setFileDownloadCategory({
  romId,
  fileId,
  category,
  resetToDetected = false,
}: {
  romId: number;
  fileId: number;
  category: DownloadCategory | null;
  resetToDetected?: boolean;
}) {
  return api.put(`/roms/${romId}/files/${fileId}/download-category`, {
    category,
    ...(resetToDetected ? { reset_to_detected: true } : {}),
  });
}

export async function getSoundtrackMetadata({
  romId,
  signal,
}: {
  romId: number;
  signal?: AbortSignal;
}) {
  return api.get<SoundtrackTrackMetaSchema[]>(
    `/roms/${romId}/soundtracks/metadata`,
    {
      signal,
    },
  );
}

export async function updateUserRomProps({
  romId,
  data,
  updateLastPlayed = false,
  removeLastPlayed = false,
}: {
  romId: number;
  data: Partial<RomUserData>;
  updateLastPlayed?: boolean;
  removeLastPlayed?: boolean;
}) {
  const params = new URLSearchParams();
  if (updateLastPlayed) {
    params.set("update_last_played", "true");
  } else if (removeLastPlayed) {
    params.set("remove_last_played", "true");
  }
  const query = params.toString();
  return api.put<RomUserSchema>(
    `/roms/${romId}/props${query ? `?${query}` : ""}`,
    data,
  );
}

// Multi-note management functions
export async function createRomNote({
  romId,
  noteData,
}: {
  romId: number;
  noteData: {
    title: string;
    content?: string;
    is_public?: boolean;
    tags?: string[];
  };
}) {
  return api.post<UserNoteSchema>(`/roms/${romId}/notes`, noteData);
}

export async function updateRomNote({
  romId,
  noteId,
  noteData,
}: {
  romId: number;
  noteId: number;
  noteData: {
    title?: string;
    content?: string;
    is_public?: boolean;
    tags?: string[];
  };
}) {
  return api.put<UserNoteSchema>(`/roms/${romId}/notes/${noteId}`, noteData);
}

export async function deleteRomNote({
  romId,
  noteId,
}: {
  romId: number;
  noteId: number;
}) {
  return api.delete<UserNoteSchema>(`/roms/${romId}/notes/${noteId}`);
}

export async function getRomNotes({
  romId,
  publicOnly = false,
  search,
  tags,
}: {
  romId: number;
  publicOnly?: boolean;
  search?: string;
  tags?: string[];
}) {
  return api.get<UserNoteSchema[]>(`/roms/${romId}/notes`, {
    params: {
      public_only: publicOnly,
      search,
      tags: tags?.join(","),
    },
  });
}

export async function getRomFilters() {
  return api.get<RomFiltersDict>("/roms/filters");
}
