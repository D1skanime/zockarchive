/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { MetadataCompanyRoleSchema } from './MetadataCompanyRoleSchema';
import type { MetadataFacetOptionSchema } from './MetadataFacetOptionSchema';
export type RomMetadataSchema = {
    age_ratings: Array<string>;
    average_rating: (number | null);
    collections: Array<string>;
    companies: Array<string>;
    company_roles?: Array<MetadataCompanyRoleSchema>;
    first_release_date: (number | null);
    franchises: Array<string>;
    game_modes: Array<string>;
    genre_ids?: Array<string>;
    genre_options?: Array<MetadataFacetOptionSchema>;
    genres: Array<string>;
    main_developer: (string | null);
    pc_release_date: (number | null);
    player_count: string;
    publishers?: Array<string>;
    rom_id: number;
    theme_ids?: Array<string>;
    theme_options?: Array<MetadataFacetOptionSchema>;
    themes?: Array<string>;
};

