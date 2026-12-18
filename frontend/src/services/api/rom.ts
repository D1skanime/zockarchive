import { bulkDownloadRoms, downloadRom, searchRom } from "./rom-downloads";
import {
  getRecentPlayedRoms,
  getRecentRoms,
  getRom,
  getRomSimple,
  getRoms,
  RECENT_PLAYED_ROMS_LIMIT,
  RECENT_ROMS_LIMIT,
  romApi,
} from "./rom-library";
import {
  getPcComponentMetadataCandidates,
  getPcLocalMediaCandidates,
  getPcMetadataCandidates,
  getRomByMetadataProvider,
  searchPcComponentMetadataCandidates,
  searchPcMetadataCandidates,
  selectPcComponentMetadataCandidate,
  selectPcLocalMedia,
  selectPcMetadataCandidate,
} from "./rom-matcher";
import {
  deleteOwnedMedia,
  getOwnedMedia,
  removeOwnedMediaPlacement,
  replaceLocalBackgroundAudio,
  replaceOwnedBackgroundAudio,
  replaceOwnedMediaPlacements,
  setOwnedMediaPlacement,
  updateManualDescription,
  updatePcComponentManualDescription,
  uploadOwnedMedia,
} from "./rom-media";
import {
  createRomNote,
  deleteRomNote,
  getRomFilters,
  getRomNotes,
  getSoundtrackMetadata,
  redownloadManual,
  removeManual,
  setFileDownloadCategory,
  updateRom,
  updateRomNote,
  updateUserRomProps,
  uploadManual,
  uploadManuals,
} from "./rom-mutations";
import { refreshOwnedMedia } from "./rom-provider-media";

export { romApi, RECENT_PLAYED_ROMS_LIMIT, RECENT_ROMS_LIMIT };
export type {
  GetRomsParams,
  PcMatchableComponentKind,
  PcMatcherCandidate,
  PcMatcherSearchResult,
} from "./rom-library";
export type { UpdateRom } from "./rom-mutations";

/**
 * Backwards-compatible facade for the ROM API domains.
 *
 * Consumers retain one stable import while requests are organized by their
 * library, media, metadata, download, and mutation responsibilities.
 */
export default {
  getRoms,
  getRecentRoms,
  getRecentPlayedRoms,
  getRom,
  getRomSimple,
  getOwnedMedia,
  refreshOwnedMedia,
  setOwnedMediaPlacement,
  removeOwnedMediaPlacement,
  replaceOwnedMediaPlacements,
  replaceLocalBackgroundAudio,
  replaceOwnedBackgroundAudio,
  uploadOwnedMedia,
  deleteOwnedMedia,
  updateManualDescription,
  updatePcComponentManualDescription,
  getPcMetadataCandidates,
  searchPcMetadataCandidates,
  selectPcMetadataCandidate,
  getPcComponentMetadataCandidates,
  searchPcComponentMetadataCandidates,
  selectPcComponentMetadataCandidate,
  getPcLocalMediaCandidates,
  selectPcLocalMedia,
  getRomByMetadataProvider,
  downloadRom,
  bulkDownloadRoms,
  searchRom,
  updateRom,
  uploadManual,
  uploadManuals,
  removeManual,
  redownloadManual,
  setFileDownloadCategory,
  getSoundtrackMetadata,
  updateUserRomProps,
  createRomNote,
  updateRomNote,
  deleteRomNote,
  getRomNotes,
  getRomFilters,
};
