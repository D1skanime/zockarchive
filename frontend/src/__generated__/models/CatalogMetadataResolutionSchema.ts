/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogDescriptionResolutionSchema } from './CatalogDescriptionResolutionSchema';
/**
 * Effective values without exposing package or provider payloads.
 */
export type CatalogMetadataResolutionSchema = {
    title: (string | null);
    title_source: string;
    description: CatalogDescriptionResolutionSchema;
    localized_descriptions: Record<string, string>;
    namespace: (string | null);
    catalog_id: (string | null);
};
