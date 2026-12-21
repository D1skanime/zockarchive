/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogDescriptionResolutionSchema } from './CatalogDescriptionResolutionSchema';
/**
 * Effective catalog-aware values without exposing package or provider payloads.
 */
export type CatalogMetadataResolutionSchema = {
    catalog_id: (string | null);
    description: CatalogDescriptionResolutionSchema;
    namespace: (string | null);
    title: (string | null);
    title_source: string;
};
