/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogSearchItem } from './CatalogSearchItem';
export type CatalogSearchResponse = {
    generation_id: (number | null);
    projection_version: (number | null);
    items: Array<CatalogSearchItem>;
    next_cursor: (string | null);
};
