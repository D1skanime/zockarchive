/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * Transport-only manual package input, with no client filesystem paths.
 */
export type CatalogPackageImport = {
    manifest: string;
    shards: Record<string, string>;
    source_label: string;
    trust_level: 'local' | 'official';
    signature?: (string | null);
};
