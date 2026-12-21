import type {
  DetailedRomSchema,
  SimpleRomSchema,
  PcMetadataCandidatesResponse,
  PcMetadataCandidateSchema,
} from "@/__generated__";
import { type CustomLimitOffsetPage_SimpleRomSchema_ as GetRomsResponse } from "@/__generated__/models/CustomLimitOffsetPage_SimpleRomSchema_";
import api from "@/services/api";

export const romApi = api;
type DetailedRom = DetailedRomSchema;
type SimpleRom = SimpleRomSchema;
export type PcMatchableComponentKind =
  "base" | "update" | "dlc" | "hotfix" | "language_pack" | "extra";
export type PcMatcherCandidate = PcMetadataCandidateSchema & {
  provider: string;
};
export interface PcMatcherSearchResult {
  expectedVersion: string;
  candidates: PcMatcherCandidate[];
}

export function normalizePcMatcherCandidates(
  response: PcMetadataCandidatesResponse,
): PcMatcherSearchResult {
  return {
    expectedVersion: response.expected_version,
    candidates: Object.values(response.providers).flatMap((provider) =>
      provider.available
        ? provider.candidates.map((candidate) => ({
            ...candidate,
            provider: provider.provider,
          }))
        : [],
    ),
  };
}

export interface GetRomsParams {
  platformIds?: number[] | null;
  collectionId?: number | null;
  virtualCollectionId?: string | null;
  smartCollectionId?: number | null;
  searchTerm?: string | null;
  limit?: number;
  offset?: number;
  orderBy?: string | null;
  orderDir?: string | null;
  filterMatched?: boolean | null;
  filterFavorites?: boolean | null;
  filterDuplicates?: boolean | null;
  filterPlayables?: boolean | null;
  filterRA?: boolean | null;
  filterSaves?: boolean | null;
  filterStates?: boolean | null;
  filterSoundtrack?: boolean | null;
  filterMissing?: boolean | null;
  filterVerified?: boolean | null;
  groupByMetaId?: boolean;
  // Multi-value filters
  selectedGenres?: string[] | null;
  selectedThemes?: string[] | null;
  selectedFranchises?: string[] | null;
  selectedCollections?: string[] | null;
  selectedCompanies?: string[] | null;
  selectedAgeRatings?: string[] | null;
  selectedRegions?: string[] | null;
  selectedLanguages?: string[] | null;
  selectedPlayerCounts?: string[] | null;
  selectedMetadataProviders?: string[] | null;
  selectedTags?: string[] | null;
  selectedStatuses?: string[] | null;
  // Logic operators for multi-value filters
  genresLogic?: string | null;
  themesLogic?: string | null;
  franchisesLogic?: string | null;
  collectionsLogic?: string | null;
  companiesLogic?: string | null;
  ageRatingsLogic?: string | null;
  regionsLogic?: string | null;
  languagesLogic?: string | null;
  statusesLogic?: string | null;
  playerCountsLogic?: string | null;
  metadataProvidersLogic?: string | null;
  tagsLogic?: string | null;
  withCharIndex?: boolean;
  withFilterValues?: boolean;
  withRomIdIndex?: boolean;
  withTotal?: boolean;
  // Cancel an in-flight request
  signal?: AbortSignal;
}

export async function getRoms({
  platformIds = null,
  collectionId = null,
  virtualCollectionId = null,
  smartCollectionId = null,
  searchTerm = null,
  limit = 72,
  offset = 0,
  orderBy = "",
  orderDir = "asc",
  filterMatched = null,
  filterFavorites = null,
  filterDuplicates = null,
  filterPlayables = null,
  filterRA = null,
  filterSaves = null,
  filterStates = null,
  filterSoundtrack = null,
  filterMissing = null,
  filterVerified = null,
  groupByMetaId = false,
  selectedGenres = null,
  selectedThemes = null,
  selectedFranchises = null,
  selectedCollections = null,
  selectedCompanies = null,
  selectedAgeRatings = null,
  selectedRegions = null,
  selectedLanguages = null,
  selectedPlayerCounts = null,
  selectedMetadataProviders = null,
  selectedTags = null,
  selectedStatuses = null,
  // Logic operators
  genresLogic = null,
  themesLogic = null,
  franchisesLogic = null,
  collectionsLogic = null,
  companiesLogic = null,
  ageRatingsLogic = null,
  regionsLogic = null,
  languagesLogic = null,
  statusesLogic = null,
  playerCountsLogic = null,
  metadataProvidersLogic = null,
  tagsLogic = null,
  withCharIndex = undefined,
  withFilterValues = undefined,
  withRomIdIndex = undefined,
  withTotal = undefined,
  signal = undefined,
}: GetRomsParams) {
  const params = {
    platform_ids:
      platformIds && platformIds.length > 0 ? platformIds : undefined,
    collection_id: collectionId,
    virtual_collection_id: virtualCollectionId,
    smart_collection_id: smartCollectionId,
    search_term: searchTerm,
    limit: limit,
    offset: offset,
    order_by: orderBy,
    order_dir: orderDir,
    group_by_meta_id: groupByMetaId,
    genres:
      selectedGenres && selectedGenres.length > 0 ? selectedGenres : undefined,
    themes:
      selectedThemes && selectedThemes.length > 0 ? selectedThemes : undefined,
    franchises:
      selectedFranchises && selectedFranchises.length > 0
        ? selectedFranchises
        : undefined,
    collections:
      selectedCollections && selectedCollections.length > 0
        ? selectedCollections
        : undefined,
    companies:
      selectedCompanies && selectedCompanies.length > 0
        ? selectedCompanies
        : undefined,
    age_ratings:
      selectedAgeRatings && selectedAgeRatings.length > 0
        ? selectedAgeRatings
        : undefined,
    statuses:
      selectedStatuses && selectedStatuses.length > 0
        ? selectedStatuses
        : undefined,
    regions:
      selectedRegions && selectedRegions.length > 0
        ? selectedRegions
        : undefined,
    languages:
      selectedLanguages && selectedLanguages.length > 0
        ? selectedLanguages
        : undefined,
    player_counts:
      selectedPlayerCounts && selectedPlayerCounts.length > 0
        ? selectedPlayerCounts
        : undefined,
    metadata_providers:
      selectedMetadataProviders && selectedMetadataProviders.length > 0
        ? selectedMetadataProviders
        : undefined,
    tags: selectedTags && selectedTags.length > 0 ? selectedTags : undefined,
    // Logic operators
    genres_logic:
      selectedGenres && selectedGenres.length > 0
        ? genresLogic || "any"
        : undefined,
    themes_logic:
      selectedThemes && selectedThemes.length > 0
        ? themesLogic || "any"
        : undefined,
    franchises_logic:
      selectedFranchises && selectedFranchises.length > 0
        ? franchisesLogic || "any"
        : undefined,
    collections_logic:
      selectedCollections && selectedCollections.length > 0
        ? collectionsLogic || "any"
        : undefined,
    companies_logic:
      selectedCompanies && selectedCompanies.length > 0
        ? companiesLogic || "any"
        : undefined,
    age_ratings_logic:
      selectedAgeRatings && selectedAgeRatings.length > 0
        ? ageRatingsLogic || "any"
        : undefined,
    regions_logic:
      selectedRegions && selectedRegions.length > 0
        ? regionsLogic || "any"
        : undefined,
    languages_logic:
      selectedLanguages && selectedLanguages.length > 0
        ? languagesLogic || "any"
        : undefined,
    statuses_logic:
      selectedStatuses && selectedStatuses.length > 0
        ? statusesLogic || "any"
        : undefined,
    player_counts_logic:
      selectedPlayerCounts && selectedPlayerCounts.length > 0
        ? playerCountsLogic || "any"
        : undefined,
    metadata_providers_logic:
      selectedMetadataProviders && selectedMetadataProviders.length > 0
        ? metadataProvidersLogic || "any"
        : undefined,
    tags_logic:
      selectedTags && selectedTags.length > 0 ? tagsLogic || "any" : undefined,
    ...(filterMatched !== null ? { matched: filterMatched } : {}),
    ...(filterFavorites !== null ? { favorite: filterFavorites } : {}),
    ...(filterDuplicates !== null ? { duplicate: filterDuplicates } : {}),
    ...(filterPlayables !== null ? { playable: filterPlayables } : {}),
    ...(filterMissing !== null ? { missing: filterMissing } : {}),
    ...(filterRA !== null ? { has_ra: filterRA } : {}),
    ...(filterSaves !== null ? { has_saves: filterSaves } : {}),
    ...(filterStates !== null ? { has_states: filterStates } : {}),
    ...(filterSoundtrack !== null ? { has_soundtrack: filterSoundtrack } : {}),
    ...(filterVerified !== null ? { verified: filterVerified } : {}),
    ...(withCharIndex !== undefined ? { with_char_index: withCharIndex } : {}),
    ...(withFilterValues !== undefined
      ? { with_filter_values: withFilterValues }
      : {}),
    ...(withRomIdIndex !== undefined
      ? { with_rom_id_index: withRomIdIndex }
      : {}),
    ...(withTotal !== undefined ? { with_total: withTotal } : {}),
  };

  return api.get<GetRomsResponse>(`/roms`, {
    params,
    signal,
  });
}

export const RECENT_ROMS_LIMIT = 15;
export const RECENT_PLAYED_ROMS_LIMIT = 15;

export async function getRecentRoms() {
  return api.get<GetRomsResponse>("/roms", {
    params: {
      order_by: "id",
      order_dir: "desc",
      limit: RECENT_ROMS_LIMIT,
      with_char_index: false,
      with_filter_values: false,
      with_rom_id_index: false,
    },
  });
}

export async function getRecentPlayedRoms() {
  return api.get<GetRomsResponse>("/roms", {
    params: {
      order_by: "last_played",
      order_dir: "desc",
      limit: RECENT_PLAYED_ROMS_LIMIT,
      with_char_index: false,
      with_filter_values: false,
      with_rom_id_index: false,
      last_played: true,
    },
  });
}

export async function getRom({
  romId,
  signal,
  metadataLocale,
}: {
  romId: number;
  signal?: AbortSignal;
  metadataLocale?: string;
}) {
  return api.get<DetailedRom>(`/roms/${romId}`, {
    signal,
    params: { metadata_locale: metadataLocale },
  });
}

export async function getRomSimple({
  romId,
  signal,
}: {
  romId: number;
  signal?: AbortSignal;
}) {
  // `/roms/{id}/simple` — returns `SimpleRomSchema` with no eager-loaded
  // notes / saves / states / screenshots / collections arrays. Designed
  // for the v2 gallery card's per-card fetch path. Detail-level data is
  // pulled on demand (game details page, quick-note dialog open).
  return api.get<SimpleRom>(`/roms/${romId}/simple`, { signal });
}
