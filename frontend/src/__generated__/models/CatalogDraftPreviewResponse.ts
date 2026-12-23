/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogDraftFieldResponse } from './CatalogDraftFieldResponse';
export type CatalogDraftPreviewResponse = {
    id: number;
    namespace: string;
    catalog_id: string;
    status: string;
    source_label: string;
    exportable_fields: number;
    fields: Array<CatalogDraftFieldResponse>;
};
