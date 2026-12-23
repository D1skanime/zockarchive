/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * Read-only description projection with source and locale provenance.
 */
export type CatalogDescriptionResolutionSchema = {
    text: (string | null);
    source: string;
    requested_locale: string;
    resolved_locale: (string | null);
    catalog_revision: (number | null);
};
