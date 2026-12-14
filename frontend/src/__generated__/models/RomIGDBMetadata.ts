/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { IGDBAgeRating } from './IGDBAgeRating';
import type { IGDBMetadataCompanyRole } from './IGDBMetadataCompanyRole';
import type { IGDBMetadataFacet } from './IGDBMetadataFacet';
import type { IGDBMetadataMultiplayerMode } from './IGDBMetadataMultiplayerMode';
import type { IGDBMetadataPlatform } from './IGDBMetadataPlatform';
import type { IGDBProviderMedia } from './IGDBProviderMedia';
import type { IGDBRelatedGame } from './IGDBRelatedGame';
export type RomIGDBMetadata = {
    age_ratings?: Array<IGDBAgeRating>;
    aggregated_rating?: (string | null);
    alternative_names?: Array<string>;
    collections?: Array<string>;
    companies?: Array<string>;
    company_roles?: Array<IGDBMetadataCompanyRole>;
    dlcs?: Array<IGDBRelatedGame>;
    expanded_games?: Array<IGDBRelatedGame>;
    expansions?: Array<IGDBRelatedGame>;
    first_release_date?: (number | null);
    franchises?: Array<string>;
    game_modes?: Array<string>;
    genre_ids?: Array<string>;
    genre_options?: Array<IGDBMetadataFacet>;
    genres?: Array<string>;
    main_developer?: (string | null);
    multiplayer_modes?: Array<IGDBMetadataMultiplayerMode>;
    pc_release_date?: (number | null);
    platforms?: Array<IGDBMetadataPlatform>;
    player_count?: string;
    ports?: Array<IGDBRelatedGame>;
    provider_media?: IGDBProviderMedia;
    publishers?: Array<string>;
    remakes?: Array<IGDBRelatedGame>;
    remasters?: Array<IGDBRelatedGame>;
    similar_games?: Array<IGDBRelatedGame>;
    theme_ids?: Array<string>;
    theme_options?: Array<IGDBMetadataFacet>;
    themes?: Array<string>;
    total_rating?: (string | null);
    youtube_video_id?: (string | null);
};

