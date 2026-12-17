/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { RomSSMetadata } from './RomSSMetadata';
import type { SteamMetadataSchema } from './SteamMetadataSchema';
export type SearchRomSchema = {
    flashpoint_id?: (string | null);
    flashpoint_url_cover?: string;
    id?: (number | null);
    igdb_id?: (number | null);
    igdb_url_cover?: string;
    is_identified: boolean;
    is_unidentified: boolean;
    launchbox_id?: (number | null);
    launchbox_url_cover?: string;
    learning_level?: (string | null);
    learning_reasons?: Array<string>;
    learning_score?: (number | null);
    libretro_id?: (string | null);
    libretro_url_cover?: string;
    moby_id?: (number | null);
    moby_url_cover?: string;
    name: string;
    platform_id: number;
    sgdb_id?: (number | null);
    sgdb_url_cover?: string;
    slug?: string;
    ss_id?: (number | null);
    ss_metadata?: (RomSSMetadata | null);
    ss_url_cover?: string;
    steam_id?: (number | null);
    steam_metadata?: (SteamMetadataSchema | null);
    steam_url_cover?: string;
    summary?: string;
};

