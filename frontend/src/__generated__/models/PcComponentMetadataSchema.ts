/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ManualMetadata } from './ManualMetadata';
import type { MetadataCompanyRoleSchema } from './MetadataCompanyRoleSchema';
import type { MetadataFacetOptionSchema } from './MetadataFacetOptionSchema';
import type { SteamMetadataSchema } from './SteamMetadataSchema';
export type PcComponentMetadataSchema = {
    company_roles?: Array<MetadataCompanyRoleSchema>;
    genre_ids?: Array<string>;
    genre_options?: Array<MetadataFacetOptionSchema>;
    igdb_id: (number | null);
    launchbox_id: (number | null);
    main_developer: (string | null);
    manual_metadata?: (ManualMetadata | null);
    metadata_source: (string | null);
    moby_id: (number | null);
    name: (string | null);
    pc_release_date: (number | null);
    provider_metadata: (Record<string, any> | null);
    publishers?: Array<string>;
    sgdb_id: (number | null);
    steam_id: (number | null);
    steam_metadata: (SteamMetadataSchema | null);
    summary: (string | null);
    theme_ids?: Array<string>;
    theme_options?: Array<MetadataFacetOptionSchema>;
    themes?: Array<string>;
};

