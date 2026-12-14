/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { SteamTextVariantSchema } from './SteamTextVariantSchema';
export type SteamMetadataSchema = {
    app_id?: (number | null);
    categories?: (Array<string> | null);
    developers?: (Array<string> | null);
    dlc_ids?: (Array<number> | null);
    fallback_fields?: (Array<string> | null);
    fallback_language?: (string | null);
    fields?: (Array<string> | null);
    fullgame?: (Record<string, (number | string)> | null);
    genres?: (Array<string> | null);
    language?: (string | null);
    platforms?: (Record<string, boolean> | null);
    publishers?: (Array<string> | null);
    release_date?: (Record<string, (string | boolean)> | null);
    source?: (string | null);
    text_variants?: (Record<string, SteamTextVariantSchema> | null);
    type?: (string | null);
};

