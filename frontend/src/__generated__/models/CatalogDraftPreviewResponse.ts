/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogDraftFieldResponse } from './CatalogDraftFieldResponse';
export type CatalogDraftPreviewResponse = {
    catalog_id: string;
    exportable_fields: number;
    fields: Array<CatalogDraftFieldResponse>;
    id: number;
    namespace: string;
    source_label: string;
    status: string;
};
